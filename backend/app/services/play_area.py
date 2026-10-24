"""The rules of the play area and its places, plus the response builders shared by all `/play-area` endpoints.

- Saving a boundary switches places outside it off; places inside are not switched on again.
- Fetching from OSM only adds new places (by `osm_id`), at most 100 per call, and only inside the boundary.
- An own place can be deleted; an OSM place only switched off. A place must lie inside the boundary to be
  added or switched on.
"""

from collections.abc import Iterable
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.play_area import Place, PlayArea
from app.schemas.play_area import (
    GeoJsonPolygon,
    PlaceKind,
    PlaceRead,
    PlaceSource,
    PlayAreaRead,
)
from app.services import geometry, osm_places
from app.services.play_area_setup import ensure_play_area

MAX_NEW_OSM_PLACES = 100


class NoBoundaryError(Exception):
    """The play area has no boundary yet (409)."""


class OutsideBoundaryError(Exception):
    """The place lies outside the boundary (422)."""


class PlaceNotFoundError(Exception):
    """No place with this id in the play area (404)."""


class OsmPlaceNotDeletableError(Exception):
    """A place from OpenStreetMap can only be switched off (409)."""


# --- Response builders ---------------------------------------------------------------------------------


def sort_places(places: Iterable[Place]) -> list[Place]:
    """Enabled first, then by name (case-insensitive), then by id. The frontend shows this order as is."""
    return sorted(places, key=lambda p: (not p.enabled, p.name.casefold(), p.id))


def build_place_read(place: Place) -> PlaceRead:
    return PlaceRead.model_validate(place)


def build_place_reads(places: Iterable[Place]) -> list[PlaceRead]:
    return [build_place_read(place) for place in sort_places(places)]


def build_play_area_read(play_area: PlayArea) -> PlayAreaRead:
    """Needs `play_area.places` loaded (`get_play_area` does that)."""
    boundary = GeoJsonPolygon.model_validate(play_area.boundary) if play_area.boundary is not None else None
    return PlayAreaRead(
        id=play_area.id,
        name=play_area.name,
        boundary=boundary,
        center_lat=play_area.center_lat,
        center_lon=play_area.center_lon,
        places=build_place_reads(play_area.places),
    )


# --- Play area -----------------------------------------------------------------------------------------


async def get_play_area(session: AsyncSession) -> PlayArea:
    """The one play area with its places loaded; created without a boundary if it is missing."""
    query = (
        select(PlayArea)
        .options(selectinload(PlayArea.places))
        .order_by(PlayArea.id)
        .limit(1)
        .execution_options(populate_existing=True)
    )
    play_area = await session.scalar(query)
    if play_area is None:
        await ensure_play_area(session)
        play_area = await session.scalar(query)
    if play_area is None:
        raise RuntimeError("play area missing right after ensure_play_area")
    return play_area


async def update_play_area(session: AsyncSession, name: str, boundary: dict[str, Any]) -> PlayArea:
    """Save name and boundary (ValueError with a Dutch reason if the boundary is not valid)."""
    clean = geometry.validate_boundary(boundary)
    play_area = await get_play_area(session)
    play_area.name = name
    play_area.boundary = clean
    play_area.center_lat, play_area.center_lon = geometry.centroid(clean)
    for place in play_area.places:
        if place.enabled and not geometry.contains(clean, place.lat, place.lon):
            place.enabled = False
    await session.commit()
    return await get_play_area(session)


def _require_boundary(play_area: PlayArea) -> dict[str, Any]:
    if play_area.boundary is None:
        raise NoBoundaryError
    return play_area.boundary


# --- Places --------------------------------------------------------------------------------------------


async def add_custom_place(session: AsyncSession, name: str, lat: float, lon: float) -> Place:
    play_area = await get_play_area(session)
    boundary = _require_boundary(play_area)
    if not geometry.contains(boundary, lat, lon):
        raise OutsideBoundaryError
    place = Place(
        play_area_id=play_area.id,
        name=name,
        kind=PlaceKind.CUSTOM.value,
        lat=lat,
        lon=lon,
        source=PlaceSource.CUSTOM.value,
        osm_id=None,
        enabled=True,
    )
    session.add(place)
    await session.commit()
    await session.refresh(place)
    return place


async def _get_place(session: AsyncSession, place_id: int) -> tuple[PlayArea, Place]:
    play_area = await get_play_area(session)
    place = next((p for p in play_area.places if p.id == place_id), None)
    if place is None:
        raise PlaceNotFoundError
    return play_area, place


async def update_place(session: AsyncSession, place_id: int, changes: dict[str, Any]) -> Place:
    """Apply only the fields that were sent (`name`, `enabled`); switching on needs a place inside."""
    play_area, place = await _get_place(session, place_id)
    if changes.get("enabled") is True and (
        play_area.boundary is None or not geometry.contains(play_area.boundary, place.lat, place.lon)
    ):
        raise OutsideBoundaryError
    if "name" in changes:
        place.name = changes["name"]
    if "enabled" in changes:
        place.enabled = changes["enabled"]
    await session.commit()
    await session.refresh(place)
    return place


async def delete_place(session: AsyncSession, place_id: int) -> None:
    _, place = await _get_place(session, place_id)
    if place.source == PlaceSource.OSM:
        raise OsmPlaceNotDeletableError
    await session.delete(place)
    await session.commit()


def merge_osm_places(play_area: PlayArea, candidates: Iterable[osm_places.OsmPlace]) -> list[Place]:
    """New places for the candidates, at most 100; known `osm_id`s and places outside are skipped."""
    boundary = _require_boundary(play_area)
    known = {place.osm_id for place in play_area.places if place.osm_id is not None}
    added: list[Place] = []
    for candidate in candidates:
        if len(added) >= MAX_NEW_OSM_PLACES:
            break
        if candidate.osm_id in known or not geometry.contains(boundary, candidate.lat, candidate.lon):
            continue
        known.add(candidate.osm_id)
        added.append(
            Place(
                name=candidate.name,
                kind=candidate.kind.value,
                lat=candidate.lat,
                lon=candidate.lon,
                source=PlaceSource.OSM.value,
                osm_id=candidate.osm_id,
                enabled=True,
            )
        )
    play_area.places.extend(added)
    return added


async def fetch_osm_places(session: AsyncSession, http: httpx.AsyncClient) -> tuple[int, PlayArea]:
    """Fetch from Overpass and add the new places; `(added, play area)`. ExternalServiceError -> 502."""
    play_area = await get_play_area(session)
    boundary = _require_boundary(play_area)
    candidates = await osm_places.fetch_places(boundary, http)
    added = merge_osm_places(play_area, candidates)
    await session.commit()
    return len(added), await get_play_area(session)
