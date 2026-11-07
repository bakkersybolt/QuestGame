"""The game map of the play area: "Voorstel maken" (`refresh_map`), and the layers for the SVG and
`playfield.json` (`load_layers`).

Merge rules of the proposal (sprint 2 build plan, "Gewenste situatie"):
- merged on `osm_id`; targets with `user_edited` or `dismissed` are left alone;
- an existing, unedited OSM target gets the new position, name and kind;
- OSM targets that are no longer proposed stay as they are (the admin removes them himself).
"""

import datetime
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.play_area import Place, PlayArea
from app.schemas.play_area import MapRefreshResult, PlaceSource
from app.schemas.playfield import Playfield
from app.services.play_area import NoBoundaryError, build_play_area_read, get_play_area, resolve_base
from app.services.playfield import overpass
from app.services.playfield.export import build_playfield
from app.services.playfield.extract import Candidate, MapLayers, extract, layers_from_json, layers_to_json
from app.services.playfield.projection import LocalProjection
from app.services.playfield.render_svg import MapTarget, MapView, render_svg
from app.services.playfield.targets import propose_targets
from app.services.playfield.yard import load_yard, mark_own_buildings, own_candidates

MAX_NAME_LENGTH = 100


def _boundary(play_area: PlayArea) -> dict[str, Any]:
    if play_area.boundary is None:
        raise NoBoundaryError
    return play_area.boundary


def _own_places(play_area: PlayArea) -> list[Place]:
    return [p for p in play_area.places if p.source == PlaceSource.CUSTOM and p.enabled and not p.dismissed]


def _merge(
    play_area: PlayArea, proposal: list[Candidate], projection: LocalProjection
) -> tuple[int, int, int]:
    """`(added, updated, kept_edited)` for the OSM targets of the proposal."""
    existing = {p.osm_id: p for p in play_area.places if p.osm_id is not None}
    added = updated = kept = 0
    for c in proposal:
        if c.osm_id is None:
            continue
        lat, lon = projection.to_latlon(c.x, c.y)
        name = c.label[:MAX_NAME_LENGTH]
        place = existing.get(c.osm_id)
        if place is None:
            play_area.places.append(
                Place(
                    name=name,
                    kind=c.kind.value,
                    lat=lat,
                    lon=lon,
                    source=PlaceSource.OSM.value,
                    osm_id=c.osm_id,
                    enabled=True,
                )
            )
            added += 1
        elif place.user_edited:
            kept += 1
        elif (place.name, place.kind, place.lat, place.lon) != (name, c.kind.value, lat, lon):
            place.name, place.kind, place.lat, place.lon = name, c.kind.value, lat, lon
            updated += 1
    return added, updated, kept


async def refresh_map(session: AsyncSession, client: httpx.AsyncClient) -> MapRefreshResult:
    """Fetch OSM around the base, store the layer (WGS84) and merge the proposal into `places`.

    NoBoundaryError -> 409; ExternalServiceError (all Overpass servers fail) -> 502.
    """
    play_area = await get_play_area(session)
    boundary = _boundary(play_area)
    base = resolve_base(play_area)
    projection = LocalProjection(*base)
    query = overpass.build_query(*base, overpass.query_radius(boundary, base, play_area.radius_m))
    osm = await overpass.fetch_osm(client, query)

    layers = extract(osm, projection)
    play_area.map_layers = layers_to_json(layers, projection)
    play_area.osm_fetched_at = datetime.datetime.now(datetime.UTC)

    dismissed = {p.osm_id for p in play_area.places if p.dismissed and p.osm_id is not None}
    candidates = [c for c in layers.candidates if c.osm_id not in dismissed]
    own = own_candidates(_own_places(play_area), projection)
    proposal = propose_targets(candidates, own, boundary, projection)
    added, updated, kept = _merge(play_area, proposal, projection)
    await session.commit()
    return MapRefreshResult(
        added=added,
        updated=updated,
        kept_edited=kept,
        base_found=layers.base_building is not None,
        layer_counts=layers.counts(),
    )


def load_layers(play_area: PlayArea) -> MapLayers:
    """The stored OSM layer plus the yard features, in meters around the base. Needs places and yard
    features loaded (`get_play_area`)."""
    projection = LocalProjection(*resolve_base(play_area))
    layers = layers_from_json(play_area.map_layers, projection)
    layers.extend(load_yard(list(play_area.yard_features), projection))
    mark_own_buildings(layers, own_candidates(_own_places(play_area), projection))
    layers.sort_areas()
    return layers


# The player never sees the address (#11 Kaart): this neutral text replaces "Game-map rond <adres>"
PLAYER_MAP_LABEL = "Kaart van je erf"


async def map_svg(session: AsyncSession, *, for_player: bool = False) -> str:
    """The SVG map; `for_player` leaves the address out of the `aria-label`."""
    play_area = await get_play_area(session)
    boundary = _boundary(play_area)
    read = build_play_area_read(play_area)
    projection = LocalProjection(read.base.lat, read.base.lon)
    targets = []
    for p in read.places:
        if p.number is not None:
            x, y = projection.to_xy(p.lat, p.lon)
            targets.append(MapTarget(p.number, x, y))
    view = MapView(
        radius_m=read.radius_m,
        warning_radius_m=read.warning_radius_m,
        boundary=[projection.to_xy(lat, lon) for lon, lat in boundary["coordinates"][0]],
        label=read.address or read.name,
        targets=targets,
        aria_label=PLAYER_MAP_LABEL if for_player else None,
    )
    return render_svg(load_layers(play_area), view)


async def playfield(session: AsyncSession, today: datetime.date | None = None) -> Playfield:
    play_area = await get_play_area(session)
    _boundary(play_area)
    return build_playfield(
        build_play_area_read(play_area), load_layers(play_area), today or datetime.date.today()
    )
