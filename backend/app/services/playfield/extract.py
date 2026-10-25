"""An Overpass answer (`out geom`) -> the layers of the game map, in local meters around the base.

Port of `extract` from `make_map.py`, without the selection of targets (that is `targets.py`) and without the
radius filter (the polygon decides, in `targets.py`). Buildings keep no tags: a building that is not the base
never gets a label or a target (privacy of the neighbours).

`layers_to_json` / `layers_from_json` store the OSM layer in WGS84 (`play_areas.map_layers`).
"""

import math
from dataclasses import dataclass, field
from typing import Any

from app.schemas.play_area import PlaceKind
from app.services.playfield import classify
from app.services.playfield.geometry import XY, is_closed, join_rings, nearest_point, point_in_ring
from app.services.playfield.projection import LocalProjection

LAYERS_VERSION = 1
# Without a building around the base point, the nearest building within this distance is the base
BASE_BUILDING_MAX_DISTANCE_M = 15.0


@dataclass
class Area:
    rings: list[list[XY]]
    cls: str


@dataclass
class Line:
    """A road, path, waterway or barrier. `width` in meters (roads, waterways); `kind` for barriers."""

    coords: list[XY]
    width: float = 0.0
    kind: str = ""
    name: str | None = None


@dataclass
class Building:
    ring: list[XY]
    # Drawn by the admin (a yard shed) or holding an own shed target: an own outbuilding
    own: bool = False
    base: bool = False


@dataclass
class Tree:
    x: float
    y: float
    r: float


@dataclass
class Candidate:
    """A possible target. `priority` 0 = own target; `osm_id` "<type>/<id>" (None for own targets)."""

    kind: PlaceKind
    label: str
    priority: int
    x: float
    y: float
    osm_id: str | None = None
    place_id: int | None = None

    @property
    def distance(self) -> float:
        return math.hypot(self.x, self.y)


@dataclass
class MapLayers:
    areas: list[Area] = field(default_factory=list)
    roads: list[Line] = field(default_factory=list)
    paths: list[Line] = field(default_factory=list)
    waterlines: list[Line] = field(default_factory=list)
    barriers: list[Line] = field(default_factory=list)
    buildings: list[Building] = field(default_factory=list)
    trees: list[Tree] = field(default_factory=list)
    candidates: list[Candidate] = field(default_factory=list)

    @property
    def base_building(self) -> Building | None:
        return next((b for b in self.buildings if b.base), None)

    def counts(self) -> dict[str, int]:
        return {
            "buildings": len(self.buildings),
            "roads": len(self.roads),
            "paths": len(self.paths),
            "waterways": len(self.waterlines),
            "trees": len(self.trees),
        }

    def extend(self, other: "MapLayers") -> None:
        self.areas += other.areas
        self.roads += other.roads
        self.paths += other.paths
        self.waterlines += other.waterlines
        self.barriers += other.barriers
        self.buildings += other.buildings
        self.trees += other.trees
        self.candidates += other.candidates

    def sort_areas(self) -> None:
        """Draw order of the classes (stable: OSM before yard within a class)."""
        self.areas.sort(key=lambda a: classify.AREA_STYLES[a.cls][2])


def _xy(geometry: list[dict[str, float] | None], projection: LocalProjection) -> list[XY]:
    return [projection.to_xy(g["lat"], g["lon"]) for g in geometry if g]


def _candidate(poi: classify.PoiClass, xy: XY, tags: dict[str, str], osm_id: str) -> Candidate:
    return Candidate(poi.kind, classify.poi_label(poi, tags), poi.priority, xy[0], xy[1], osm_id=osm_id)


def _way(
    element: dict[str, Any], tags: dict[str, str], osm_id: str, layers: MapLayers, p: LocalProjection
) -> None:
    coords = _xy(element.get("geometry", []), p)
    if len(coords) < 2:
        return
    closed = is_closed(coords)
    if "building" in tags:
        if closed:
            layers.buildings.append(Building(coords))
        return
    if "highway" in tags and tags.get("area") != "yes":
        highway = tags["highway"]
        if highway in classify.PATH_TYPES:
            layers.paths.append(Line(coords))
        elif highway in classify.ROAD_WIDTH or highway.endswith("_link"):
            width = classify.ROAD_WIDTH.get(highway.removesuffix("_link"), classify.DEFAULT_ROAD_WIDTH)
            layers.roads.append(Line(coords, width=width, name=tags.get("name")))
        if tags.get("bridge") == "yes":
            point, _ = nearest_point(coords)
            layers.candidates.append(_candidate(classify.BRIDGE, point, tags, osm_id))
        return
    waterway = tags.get("waterway")
    if waterway in classify.WATERWAY_WIDTH:
        layers.waterlines.append(Line(coords, width=classify.WATERWAY_WIDTH[waterway]))
        point, _ = nearest_point(coords)
        poi = classify.PoiClass(PlaceKind.WATER, classify.WATERWAY_LABELS[waterway], 1)
        layers.candidates.append(_candidate(poi, point, tags, osm_id))
        return
    if tags.get("barrier") in classify.BARRIER_KINDS:
        layers.barriers.append(Line(coords, kind=tags["barrier"]))
        return
    cls = classify.classify_area(tags) if closed else None
    if cls:
        layers.areas.append(Area([coords], cls))
        if cls in ("water", "playground"):
            point, _ = nearest_point(coords)
            if point_in_ring((0.0, 0.0), coords):
                point = (0.0, 0.0)
            poi = classify.WATER if cls == "water" else classify.PLAYGROUND
            layers.candidates.append(_candidate(poi, point, tags, osm_id))
    poi = classify.classify_poi(tags)
    if poi and closed and not cls:
        cx = sum(c[0] for c in coords) / len(coords)
        cy = sum(c[1] for c in coords) / len(coords)
        layers.candidates.append(_candidate(poi, (cx, cy), tags, osm_id))


def _relation(element: dict[str, Any], tags: dict[str, str], layers: MapLayers, p: LocalProjection) -> None:
    cls = classify.classify_area(tags)
    is_building = "building" in tags
    if not cls and not is_building:
        return
    members = [m for m in element.get("members", []) if m.get("type") == "way"]
    outers = [_xy(m.get("geometry", []), p) for m in members if m.get("role") in ("outer", "")]
    inners = [_xy(m.get("geometry", []), p) for m in members if m.get("role") == "inner"]
    if is_building:
        layers.buildings += [Building(r) for r in join_rings(outers) if len(r) >= 3]
        return
    rings = [r for r in join_rings(outers) + join_rings(inners) if len(r) >= 3]
    if rings and cls:
        layers.areas.append(Area(rings, cls))


def find_base_building(buildings: list[Building]) -> Building | None:
    """The building around the base point (0, 0), else the nearest one within 15 m, else None."""
    for building in buildings:
        if point_in_ring((0.0, 0.0), building.ring):
            return building
    if not buildings:
        return None
    nearest = min(buildings, key=lambda b: nearest_point(b.ring)[1])
    return nearest if nearest_point(nearest.ring)[1] < BASE_BUILDING_MAX_DISTANCE_M else None


def extract(osm: dict[str, Any], projection: LocalProjection) -> MapLayers:
    """All layers and target candidates of an Overpass answer; the base building is marked (`base=True`)."""
    layers = MapLayers()
    seen: set[tuple[str, int]] = set()
    for element in osm.get("elements", []):
        key = (element["type"], element["id"])
        if key in seen:
            continue
        seen.add(key)
        tags = element.get("tags") or {}
        osm_id = f"{element['type']}/{element['id']}"
        if element["type"] == "node":
            xy = projection.to_xy(element["lat"], element["lon"])
            if tags.get("natural") == "tree":
                layers.trees.append(Tree(xy[0], xy[1], classify.OSM_TREE_RADIUS_M))
            poi = classify.classify_poi(tags)
            if poi:
                layers.candidates.append(_candidate(poi, xy, tags, osm_id))
        elif element["type"] == "way":
            _way(element, tags, osm_id, layers, projection)
        elif element["type"] == "relation":
            _relation(element, tags, layers, projection)
    base = find_base_building(layers.buildings)
    if base is not None:
        base.base = True
    layers.sort_areas()
    return layers


# --- Stored form (WGS84, [lon, lat]) ---------------------------------------------------------------------


def _to_lonlat(coords: list[XY], p: LocalProjection) -> list[list[float]]:
    out = []
    for x, y in coords:
        lat, lon = p.to_latlon(x, y)
        out.append([round(lon, 8), round(lat, 8)])
    return out


def _from_lonlat(coords: list[list[float]], p: LocalProjection) -> list[XY]:
    return [p.to_xy(lat, lon) for lon, lat in coords]


def _line_json(line: Line, p: LocalProjection) -> dict[str, Any]:
    data: dict[str, Any] = {"coords": _to_lonlat(line.coords, p)}
    if line.width:
        data["width"] = line.width
    if line.kind:
        data["kind"] = line.kind
    if line.name:
        data["name"] = line.name
    return data


def _line(data: dict[str, Any], p: LocalProjection) -> Line:
    return Line(
        _from_lonlat(data["coords"], p),
        width=float(data.get("width", 0.0)),
        kind=data.get("kind", ""),
        name=data.get("name"),
    )


def layers_to_json(layers: MapLayers, projection: LocalProjection) -> dict[str, Any]:
    """The drawn OSM layer (no candidates: those become places) plus `base_building_found`."""
    p = projection
    return {
        "version": LAYERS_VERSION,
        "base_building_found": layers.base_building is not None,
        "areas": [{"cls": a.cls, "rings": [_to_lonlat(r, p) for r in a.rings]} for a in layers.areas],
        "roads": [_line_json(r, p) for r in layers.roads],
        "paths": [_line_json(r, p) for r in layers.paths],
        "waterlines": [_line_json(r, p) for r in layers.waterlines],
        "barriers": [_line_json(r, p) for r in layers.barriers],
        "buildings": [{"ring": _to_lonlat(b.ring, p), "base": b.base} for b in layers.buildings],
        "trees": [
            {"lon": round(lon, 8), "lat": round(lat, 8), "r": t.r}
            for t in layers.trees
            for lat, lon in [p.to_latlon(t.x, t.y)]
        ],
    }


def layers_from_json(data: dict[str, Any] | None, projection: LocalProjection) -> MapLayers:
    """The stored OSM layer in local meters around `projection`'s origin; None -> empty layers."""
    if not data:
        return MapLayers()
    p = projection
    trees = []
    for t in data.get("trees", []):
        x, y = p.to_xy(t["lat"], t["lon"])
        trees.append(Tree(x, y, float(t["r"])))
    return MapLayers(
        areas=[Area([_from_lonlat(r, p) for r in a["rings"]], a["cls"]) for a in data.get("areas", [])],
        roads=[_line(r, p) for r in data.get("roads", [])],
        paths=[_line(r, p) for r in data.get("paths", [])],
        waterlines=[_line(r, p) for r in data.get("waterlines", [])],
        barriers=[_line(r, p) for r in data.get("barriers", [])],
        buildings=[
            Building(_from_lonlat(b["ring"], p), base=bool(b.get("base"))) for b in data.get("buildings", [])
        ],
        trees=trees,
    )
