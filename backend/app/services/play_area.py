"""The rules of the play area and its places, plus the response builders shared by all `/play-area` endpoints.

- Saving a boundary switches places outside it off; places inside are not switched on again.
- Fetching from OSM only adds new places (by `osm_id`), at most 100 per call, and only inside the boundary.
- An own place is deleted; an OSM place is dismissed (never returned, and a new proposal leaves it alone).
- A place must lie inside the boundary to be added, moved or switched on (the polygon is the hard limit).
- Editing an OSM place (name, kind, position) sets `user_edited`.
"""

from collections.abc import Iterable
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.play_area import Place, PlayArea
from app.models.yard_feature import YardFeature
from app.schemas.play_area import (
    BasePoint,
    GeoJsonPolygon,
    PlaceKind,
    PlaceRead,
    PlaceSource,
    PlayAreaRead,
)
from app.schemas.yard_feature import DEFAULT_CROWN_RADIUS_M, YardFeatureRead, YardKind, YardSource
from app.services import geometry, osm_places
from app.services.play_area_setup import ensure_play_area
from app.services.playfield.projection import distance_and_bearing

MAX_NEW_OSM_PLACES = 100


class NoBoundaryError(Exception):
    """The play area has no boundary yet (409)."""


class OutsideBoundaryError(Exception):
    """The place lies outside the boundary (422)."""


class PlaceNotFoundError(Exception):
    """No place with this id in the play area (404)."""


# --- Response builders ---------------------------------------------------------------------------------
# Shared by all `/play-area` endpoints (also track A's map endpoints, which call but never change them).

LatLon = tuple[float, float]


def resolve_base(play_area: PlayArea) -> LatLon:
    """The base as `(lat, lon)`: `base_lat`/`base_lon`, else the centroid of the boundary, else the center."""
    if play_area.base_lat is not None and play_area.base_lon is not None:
        return play_area.base_lat, play_area.base_lon
    if play_area.boundary is not None:
        return geometry.centroid(play_area.boundary)
    return play_area.center_lat, play_area.center_lon


def base_building_found(play_area: PlayArea) -> bool:
    """The last map refresh found the base building (`map_layers["base_building_found"]`, track A)."""
    layers = play_area.map_layers
    return bool(layers and layers.get("base_building_found"))


def build_place_read(place: Place, base: LatLon, number: int | None = None) -> PlaceRead:
    """A target with distance and direction from `base`; `number` comes from `build_play_area_read`."""
    distance_m, bearing_deg, direction = distance_and_bearing(base, (place.lat, place.lon))
    return PlaceRead(
        id=place.id,
        name=place.name,
        kind=PlaceKind(place.kind),
        lat=place.lat,
        lon=place.lon,
        source=PlaceSource(place.source),
        osm_id=place.osm_id,
        enabled=place.enabled,
        user_edited=bool(place.user_edited),
        number=number if place.enabled else None,
        distance_m=distance_m,
        direction=direction,
        bearing_deg=bearing_deg,
    )


def build_place_reads(places: Iterable[Place], base: LatLon) -> list[PlaceRead]:
    """Not dismissed targets: the enabled ones numbered 1, 2, ... by distance (equal distance by id), then the
    disabled ones (no number) by distance. The frontend shows this order as is."""
    reads = [build_place_read(place, base) for place in places if not place.dismissed]
    reads.sort(key=lambda r: (not r.enabled, r.distance_m, r.id))
    number = 0
    for read in reads:
        if read.enabled:
            number += 1
            read.number = number
    return reads


def build_yard_feature_read(feature: YardFeature) -> YardFeatureRead:
    crown = feature.crown_radius_m
    if feature.kind == YardKind.TREE and crown is None:
        crown = DEFAULT_CROWN_RADIUS_M
    return YardFeatureRead(
        id=feature.id,
        kind=YardKind(feature.kind),
        geometry=feature.geometry,
        label=feature.label,
        crown_radius_m=crown,
        needs_check=feature.needs_check,
        source=YardSource(feature.source),
    )


def build_play_area_read(play_area: PlayArea) -> PlayAreaRead:
    """Needs `play_area.places` and `play_area.yard_features` loaded (`get_play_area` does that)."""
    boundary = GeoJsonPolygon.model_validate(play_area.boundary) if play_area.boundary is not None else None
    base = resolve_base(play_area)
    return PlayAreaRead(
        id=play_area.id,
        name=play_area.name,
        boundary=boundary,
        center_lat=play_area.center_lat,
        center_lon=play_area.center_lon,
        address=play_area.address,
        base=BasePoint(lat=base[0], lon=base[1], found=base_building_found(play_area)),
        radius_m=play_area.radius_m,
        warning_margin_m=play_area.warning_margin_m,
        warning_radius_m=play_area.radius_m - play_area.warning_margin_m,
        has_map_layers=play_area.map_layers is not None,
        osm_fetched_at=play_area.osm_fetched_at,
        places=build_place_reads(play_area.places, base),
        yard_features=[build_yard_feature_read(f) for f in play_area.yard_features],
    )


# --- Play area -----------------------------------------------------------------------------------------


async def get_play_area(session: AsyncSession) -> PlayArea:
    """The one play area with its places loaded; created without a boundary if it is missing."""
    query = (
        select(PlayArea)
        .options(selectinload(PlayArea.places), selectinload(PlayArea.yard_features))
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


async def update_play_area(session: AsyncSession, changes: dict[str, Any]) -> PlayArea:
    """Apply the fields that were sent (PATCH semantics, `exclude_unset`): `name`, `boundary`, `address`,
    `base_lat`/`base_lon` (both null = clear the base), `radius_m`, `warning_margin_m`.

    ValueError with a Dutch reason if the boundary is not valid or the margin is not smaller than the radius
    (checked against the stored value of the one that was not sent). The center is the centroid of the
    boundary; targets outside a new boundary are switched off.
    """
    play_area = await get_play_area(session)
    clean = geometry.validate_boundary(changes["boundary"]) if changes.get("boundary") is not None else None
    radius = changes.get("radius_m", play_area.radius_m)
    margin = changes.get("warning_margin_m", play_area.warning_margin_m)
    if not 0 < margin < radius:
        raise ValueError("de waarschuwingsmarge moet kleiner zijn dan de straal")

    if "name" in changes:
        play_area.name = changes["name"]
    if "address" in changes:
        play_area.address = changes["address"]
    if "base_lat" in changes:
        play_area.base_lat = changes["base_lat"]
        play_area.base_lon = changes["base_lon"]
    play_area.radius_m = radius
    play_area.warning_margin_m = margin
    if clean is not None:
        play_area.boundary = clean
        play_area.center_lat, play_area.center_lon = geometry.centroid(clean)
        for place in play_area.places:
            if place.enabled and not geometry.contains(clean, place.lat, place.lon):
                place.enabled = False
    elif play_area.boundary is None and play_area.base_lat is not None and play_area.base_lon is not None:
        # No boundary yet: the map opens on the base
        play_area.center_lat, play_area.center_lon = play_area.base_lat, play_area.base_lon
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
    """The place, if it belongs to the play area and is not dismissed (PlaceNotFoundError otherwise)."""
    play_area = await get_play_area(session)
    place = next((p for p in play_area.places if p.id == place_id and not p.dismissed), None)
    if place is None:
        raise PlaceNotFoundError
    return play_area, place


def _inside(play_area: PlayArea, lat: float, lon: float) -> bool:
    return play_area.boundary is not None and geometry.contains(play_area.boundary, lat, lon)


async def update_place(session: AsyncSession, place_id: int, changes: dict[str, Any]) -> Place:
    """Apply only the fields that were sent (`name`, `enabled`, `kind`, `lat`/`lon`).

    The (new) position must lie inside the boundary when the place is moved, and when it is (or stays)
    enabled after the change; otherwise OutsideBoundaryError. `name`, `kind` or a move on an OSM place sets
    `user_edited`, so a new proposal leaves it alone.
    """
    play_area, place = await _get_place(session, place_id)
    lat = changes.get("lat", place.lat)
    lon = changes.get("lon", place.lon)
    moved = "lat" in changes and (lat, lon) != (place.lat, place.lon)
    if (moved or changes.get("enabled") is True) and not _inside(play_area, lat, lon):
        raise OutsideBoundaryError
    if "name" in changes:
        place.name = changes["name"]
    if "enabled" in changes:
        place.enabled = changes["enabled"]
    if "kind" in changes:
        place.kind = PlaceKind(changes["kind"]).value
    if moved:
        place.lat, place.lon = lat, lon
    edited = {"name", "kind"} & changes.keys() or moved
    if edited and place.source == PlaceSource.OSM:
        place.user_edited = True
    await session.commit()
    await session.refresh(place)
    return place


async def delete_place(session: AsyncSession, place_id: int) -> None:
    """An own place is deleted; an OSM place is dismissed, so a new proposal does not bring it back."""
    _, place = await _get_place(session, place_id)
    if place.source == PlaceSource.OSM:
        place.dismissed = True
        place.enabled = False
    else:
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
