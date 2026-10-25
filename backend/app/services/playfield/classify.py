"""OSM tags -> map classes, styles, widths and target kinds. Port of the classification of `make_map.py`.

The Dutch labels ("Bankje", "Sloot") are texts the user sees (target names); everything else is English.
"""

from dataclasses import dataclass

from app.schemas.play_area import PlaceKind

# class: (fill, stroke, draw order)
AREA_STYLES: dict[str, tuple[str, str, int]] = {
    "residential": ("#e9e4cf", "none", 0),
    "farmland": ("#dfe6b3", "#c9d39a", 1),
    "meadow": ("#cfe3a4", "#b6cf86", 1),
    "grass": ("#bfdc8f", "#a5c874", 2),
    "garden": ("#c6e09a", "#a9c97b", 2),
    "farmyard": ("#e6d9b8", "#d1c299", 2),
    "paved": ("#d9d6cf", "#c3bfb5", 3),
    "sand": ("#efdfa8", "#dac985", 3),
    "scrub": ("#a9cc7e", "#8fb663", 3),
    "wood": ("#8cbd6b", "#6f9f52", 4),
    "playground": ("#f3d38a", "#d8b45f", 5),
    "tree_belt": ("#79ad5c", "#5a8f45", 4),
    "water": ("#8fcbe8", "#5fa9cf", 6),
}

ROAD_WIDTH: dict[str, float] = {
    "motorway": 12,
    "trunk": 10,
    "primary": 8,
    "secondary": 7,
    "tertiary": 6.5,
    "residential": 5.5,
    "unclassified": 5.5,
    "living_street": 5,
    "road": 5,
    "service": 3.5,
    "track": 3,
    "pedestrian": 4,
}
DEFAULT_ROAD_WIDTH = 5.0
PATH_TYPES = {"footway", "path", "cycleway", "bridleway", "steps", "corridor"}
WATERWAY_WIDTH: dict[str, float] = {"ditch": 1.6, "drain": 1.8, "stream": 2.5, "canal": 8, "river": 12}
WATERWAY_LABELS = {"ditch": "Sloot", "drain": "Sloot", "stream": "Beek", "canal": "Vaart", "river": "Rivier"}
BARRIER_KINDS = {"hedge", "fence", "wall", "retaining_wall"}
OSM_TREE_RADIUS_M = 2.3


@dataclass(frozen=True)
class PoiClass:
    kind: PlaceKind
    label: str
    # 0 = own target, 1 = best OSM target ... 3 = filler
    priority: int


# Objects that can be a quest target: (tag, value) -> class, first match wins
POI_TAGS: list[tuple[tuple[str, str], PoiClass]] = [
    (("leisure", "playground"), PoiClass(PlaceKind.PLAYGROUND, "Speeltuin", 1)),
    (("amenity", "bench"), PoiClass(PlaceKind.BENCH, "Bankje", 1)),
    (("leisure", "picnic_table"), PoiClass(PlaceKind.PICNIC_TABLE, "Picknicktafel", 1)),
    (("amenity", "post_box"), PoiClass(PlaceKind.POST_BOX, "Brievenbus", 2)),
    (("tourism", "information"), PoiClass(PlaceKind.INFO_BOARD, "Informatiebord", 2)),
    (("man_made", "bridge"), PoiClass(PlaceKind.BRIDGE, "Brug", 1)),
    (("bridge", "yes"), PoiClass(PlaceKind.BRIDGE, "Brug", 1)),
    (("barrier", "gate"), PoiClass(PlaceKind.GATE, "Hek", 2)),
    (("barrier", "stile"), PoiClass(PlaceKind.STILE, "Overstapje", 2)),
    (("amenity", "waste_basket"), PoiClass(PlaceKind.WASTE_BASKET, "Afvalbak", 3)),
    (("highway", "street_lamp"), PoiClass(PlaceKind.STREET_LAMP, "Lantaarnpaal", 3)),
    (("man_made", "flagpole"), PoiClass(PlaceKind.FLAGPOLE, "Vlaggenmast", 2)),
    (("natural", "tree"), PoiClass(PlaceKind.TREE, "Boom", 2)),
]
BRIDGE = PoiClass(PlaceKind.BRIDGE, "Brug", 1)
WATER = PoiClass(PlaceKind.WATER, "Water", 1)
PLAYGROUND = PoiClass(PlaceKind.PLAYGROUND, "Speeltuin", 1)


def classify_area(tags: dict[str, str]) -> str | None:
    """The area class of a closed way or multipolygon, or None (not drawn as an area)."""
    landuse, natural, leisure = tags.get("landuse"), tags.get("natural"), tags.get("leisure")
    if (
        natural == "water"
        or tags.get("waterway") == "riverbank"
        or landuse in ("basin", "reservoir")
        or tags.get("water")
    ):
        return "water"
    if leisure == "playground":
        return "playground"
    if landuse == "forest" or natural == "wood":
        return "wood"
    if natural in ("scrub", "heath"):
        return "scrub"
    if natural in ("sand", "beach"):
        return "sand"
    if landuse in ("grass", "village_green", "recreation_ground") or natural == "grassland":
        return "grass"
    if leisure in ("park", "pitch"):
        return "grass"
    if leisure == "garden" or landuse == "allotments":
        return "garden"
    if landuse == "meadow":
        return "meadow"
    if landuse in ("farmland", "orchard", "plant_nursery"):
        return "farmland"
    if landuse == "farmyard":
        return "farmyard"
    if tags.get("amenity") == "parking" or tags.get("area:highway") or landuse == "construction":
        return "paved"
    if landuse in ("residential", "commercial", "industrial", "retail"):
        return "residential"
    return None


def classify_poi(tags: dict[str, str]) -> PoiClass | None:
    for (key, value), poi in POI_TAGS:
        if tags.get(key) == value:
            return poi
    return None


def poi_label(poi: PoiClass, tags: dict[str, str]) -> str:
    """The target name: water gets its `name` tag or the kind label; others "Bankje 'De Linde'"."""
    name = (tags.get("name") or "").strip()
    if poi.kind is PlaceKind.WATER:
        return name or poi.label
    return f"{poi.label} '{name}'" if name else poi.label
