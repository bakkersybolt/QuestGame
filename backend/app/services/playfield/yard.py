"""Yard features and own targets -> the same `MapLayers` structure as the OSM layer (port of `load_extra`).

A yard shed is an own outbuilding; an OSM building with an own shed target inside is one too. An unknown
`kind` is logged and skipped, never a crash.
"""

import logging
from typing import Any, Protocol

from app.schemas.play_area import PlaceKind
from app.schemas.yard_feature import DEFAULT_CROWN_RADIUS_M
from app.services.playfield.classify import WATERWAY_WIDTH
from app.services.playfield.extract import Area, Building, Candidate, Line, MapLayers, Tree
from app.services.playfield.geometry import point_in_ring
from app.services.playfield.projection import LocalProjection

logger = logging.getLogger(__name__)

# Yard kind (Polygon) -> area class
YARD_AREA_CLASS = {
    "tree_belt": "tree_belt",
    "lawn": "grass",
    "paved": "paved",
    "garden": "garden",
    "water": "water",
    "playground": "playground",
    "sand": "sand",
}
BARRIER_KINDS = {"hedge", "fence", "wall"}
OWN_TARGET_PRIORITY = 0


class YardFeatureLike(Protocol):
    kind: str
    geometry: dict[str, Any]
    crown_radius_m: float | None


class PlaceLike(Protocol):
    id: int
    name: str
    kind: str
    lat: float
    lon: float


def load_yard(features: list[YardFeatureLike], projection: LocalProjection) -> MapLayers:
    layers = MapLayers()

    def xy(c: list[float]) -> tuple[float, float]:
        return projection.to_xy(c[1], c[0])  # GeoJSON is [lon, lat]

    for feature in features:
        kind, geometry = feature.kind, feature.geometry or {}
        gtype, coords = geometry.get("type"), geometry.get("coordinates")
        if gtype == "Polygon" and kind == "shed":
            layers.buildings.append(Building([xy(c) for c in coords[0]], own=True))
        elif gtype == "Polygon" and kind in YARD_AREA_CLASS:
            layers.areas.append(Area([[xy(c) for c in ring] for ring in coords], YARD_AREA_CLASS[kind]))
        elif gtype == "LineString" and kind == "path":
            layers.paths.append(Line([xy(c) for c in coords]))
        elif gtype == "LineString" and kind in BARRIER_KINDS:
            layers.barriers.append(Line([xy(c) for c in coords], kind=kind))
        elif gtype == "LineString" and kind in WATERWAY_WIDTH:
            layers.waterlines.append(Line([xy(c) for c in coords], width=WATERWAY_WIDTH[kind]))
        elif gtype == "Point" and kind == "tree":
            x, y = xy(coords)
            layers.trees.append(Tree(x, y, feature.crown_radius_m or DEFAULT_CROWN_RADIUS_M))
        else:
            logger.warning("Yard feature skipped: unknown kind %r with geometry %r", kind, gtype)
    return layers


def own_candidates(places: list[PlaceLike], projection: LocalProjection) -> list[Candidate]:
    """Own targets as candidates with priority 0 (they always go first)."""
    out = []
    for place in places:
        x, y = projection.to_xy(place.lat, place.lon)
        out.append(Candidate(PlaceKind(place.kind), place.name, OWN_TARGET_PRIORITY, x, y, place_id=place.id))
    return out


def mark_own_buildings(layers: MapLayers, own: list[Candidate]) -> None:
    """A building with an own shed target inside is an own outbuilding."""
    sheds = [(c.x, c.y) for c in own if c.kind is PlaceKind.SHED]
    for building in layers.buildings:
        if any(point_in_ring(s, building.ring) for s in sheds):
            building.own = True
