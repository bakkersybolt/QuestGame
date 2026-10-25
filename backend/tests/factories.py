"""Shared test scenarios: a play area, places and sample answers of Overpass and Nominatim.

Import from here, never from another test file. The samples keep the tests offline: Nominatim and Overpass are
always mocked (e.g. with `httpx.MockTransport`).
"""

import copy
import json
import math
from functools import cache
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.play_area import Place, PlayArea
from app.models.yard_feature import YardFeature

# A square of about 200 x 200 m in the center of Utrecht, as a GeoJSON Polygon ([lon, lat], closed ring)
SQUARE_UTRECHT: dict[str, Any] = {
    "type": "Polygon",
    "coordinates": [
        [
            [5.1200, 52.0898],
            [5.1229, 52.0898],
            [5.1229, 52.0916],
            [5.1200, 52.0916],
            [5.1200, 52.0898],
        ]
    ],
}
SQUARE_CENTER = {"lat": 52.0907, "lon": 5.12145}

# Points as `{"lat", "lon"}`, so a test can send `json={"name": ..., **POINT_INSIDE}`
POINT_INSIDE = {"lat": 52.0905, "lon": 5.1210}
POINT_OUTSIDE = {"lat": 52.1000, "lon": 5.1300}

UNSET: Any = object()


def square() -> dict[str, Any]:
    """A fresh copy of SQUARE_UTRECHT, safe to change in a test."""
    return copy.deepcopy(SQUARE_UTRECHT)


async def make_play_area(
    db: AsyncSession, boundary: dict[str, Any] | None = UNSET, name: str = "Speelveld"
) -> PlayArea:
    """The play area; with SQUARE_UTRECHT by default, `boundary=None` for "no boundary drawn yet"."""
    if boundary is UNSET:
        boundary = square()
    center = SQUARE_CENTER if boundary is not None else {"lat": 52.1326, "lon": 5.2913}
    play_area = PlayArea(name=name, boundary=boundary, center_lat=center["lat"], center_lon=center["lon"])
    db.add(play_area)
    await db.commit()
    await db.refresh(play_area)
    return play_area


async def make_yard_feature(db: AsyncSession, play_area: PlayArea, **overrides: Any) -> YardFeature:
    """A tree inside SQUARE_UTRECHT; override any field (`kind="path", geometry={...}`, ...)."""
    fields: dict[str, Any] = {
        "kind": "tree",
        "geometry": {"type": "Point", "coordinates": [POINT_INSIDE["lon"], POINT_INSIDE["lat"]]},
        "label": None,
        "crown_radius_m": 2.5,
        "needs_check": False,
        "source": "user",
        **overrides,
    }
    feature = YardFeature(play_area_id=play_area.id, **fields)
    db.add(feature)
    await db.commit()
    await db.refresh(feature)
    return feature


async def make_place(db: AsyncSession, play_area: PlayArea, **overrides: Any) -> Place:
    """An own place inside SQUARE_UTRECHT; override any field (`source="osm", osm_id="node/1"`, ...)."""
    fields: dict[str, Any] = {
        "name": "De grote eik",
        "kind": "custom",
        "source": "custom",
        "osm_id": None,
        "enabled": True,
        **POINT_INSIDE,
        **overrides,
    }
    place = Place(play_area_id=play_area.id, **fields)
    db.add(place)
    await db.commit()
    await db.refresh(place)
    return place


# Overpass answer (`[out:json]`, `out center;`) for SQUARE_UTRECHT: a playground (a way with a center),
# a bench without a name, a tree with and a tree without a name, and a fountain outside the boundary.
OVERPASS_SAMPLE: dict[str, Any] = {
    "version": 0.6,
    "generator": "Overpass API (test sample)",
    "elements": [
        {
            "type": "way",
            "id": 1001,
            "center": {"lat": 52.0908, "lon": 5.1215},
            "nodes": [1, 2, 3, 4, 1],
            "tags": {"leisure": "playground", "name": "Speeltuin De Wilg"},
        },
        {
            "type": "node",
            "id": 2001,
            "lat": 52.0903,
            "lon": 5.1205,
            "tags": {"amenity": "bench", "backrest": "yes"},
        },
        {
            "type": "node",
            "id": 3001,
            "lat": 52.0911,
            "lon": 5.1222,
            "tags": {"natural": "tree", "name": "De Oude Linde"},
        },
        {
            "type": "node",
            "id": 3002,
            "lat": 52.0912,
            "lon": 5.1210,
            "tags": {"natural": "tree", "species": "Quercus robur"},
        },
        {
            "type": "node",
            "id": 4001,
            "lat": 52.1000,
            "lon": 5.1300,
            "tags": {"amenity": "fountain", "name": "Fontein buiten de grens"},
        },
    ],
}

# Nominatim answer (`/search?format=jsonv2`): lat and lon are strings, as Nominatim sends them
NOMINATIM_SAMPLE: list[dict[str, Any]] = [
    {
        "place_id": 1,
        "lat": "52.0907374",
        "lon": "5.1214209",
        "category": "place",
        "type": "square",
        "display_name": "Domplein, Binnenstad, Utrecht, Nederland",
    },
    {
        "place_id": 2,
        "lat": "52.0894",
        "lon": "5.1100",
        "category": "highway",
        "type": "residential",
        "display_name": "Lange Smeestraat, Utrecht, Nederland",
    },
]


# --- Meenscharweg 39 (fixtures from the brainstorm, tests/fixtures/playfield/) ---------------------------

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "playfield"

# The base (address point) of Meenscharweg 39, as in expected_playfield.json
MEENSCHARWEG_BASE = (52.98491268, 5.86354759)
MEENSCHARWEG_ADDRESS = "Meenscharweg 39, 8467SC Vegelinsoord"

# The rectangle around the base in meters (west, east, south, north). It holds the whole yard of erf.geojson
# (x -41.7..45.7, y -26.1..44.6) and all 10 targets of expected_playfield.json, also the ditch 32.5 m south
# and the gate 41.7 m north. So it is about 100 x 88 m, larger than the 70 x 70 m of the build plan.
MEENSCHARWEG_RECT_M = (-48.0, 52.0, -38.0, 50.0)


def _offset(base: tuple[float, float], east_m: float, north_m: float) -> list[float]:
    """`[lon, lat]` at `east_m`/`north_m` from `base` (same constants as make_map.py `Proj`)."""
    lat0, lon0 = base
    kx = 111320.0 * math.cos(math.radians(lat0))
    return [lon0 + east_m / kx, lat0 + north_m / 110540.0]


def meenscharweg_polygon() -> dict[str, Any]:
    """The play boundary for the golden tests: a GeoJSON Polygon (closed ring, counterclockwise)."""
    west, east, south, north = MEENSCHARWEG_RECT_M
    corners = [(west, south), (east, south), (east, north), (west, north), (west, south)]
    return {"type": "Polygon", "coordinates": [[_offset(MEENSCHARWEG_BASE, x, y) for x, y in corners]]}


@cache
def _read_fixture(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")


def load_fixture(name: str) -> Any:
    """A fresh copy of a JSON fixture from tests/fixtures/playfield/ (e.g. "osm_raw.json")."""
    return json.loads(_read_fixture(name))


# Overpass answer (`out geom`) around Meenscharweg 39
OVERPASS_MEENSCHARWEG: dict[str, Any] = load_fixture("osm_raw.json")

# PDOK Locatieserver answer (`/free?fq=type:adres`) for "Meenscharweg 39"
PDOK_SAMPLE: dict[str, Any] = load_fixture("pdok_locatieserver.json")

# erf.geojson `poi_type` (Dutch, prototype) -> PlaceKind
ERF_POI_KINDS = {
    "boom": "tree",
    "gras": "lawn",
    "schuur": "shed",
    "erf": "yard",
    "poort": "gate",
    "pad": "path",
}


def yard_features_from_fixture() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """erf.geojson as plain fields: `(yard features, own targets)`, ready for `YardFeature(**f)` and
    `Place(**p)` (without `play_area_id`). Plain dicts, so pure tests need no database.

    - `kind` = YardKind; `r` -> `crown_radius_m`; `check` -> `needs_check`; `source` = "user".
    - `kind: poi` -> an own target (`source` = "custom") with the kind from ERF_POI_KINDS and `label` as name.
    """
    features: list[dict[str, Any]] = []
    places: list[dict[str, Any]] = []
    for item in load_fixture("erf.geojson")["features"]:
        props, geometry = item["properties"], item["geometry"]
        if props["kind"] == "poi":
            lon, lat = geometry["coordinates"]
            places.append(
                {
                    "name": props["label"],
                    "kind": ERF_POI_KINDS[props["poi_type"]],
                    "lat": lat,
                    "lon": lon,
                    "source": "custom",
                    "osm_id": None,
                    "enabled": True,
                }
            )
            continue
        features.append(
            {
                "kind": props["kind"],
                "geometry": geometry,
                "label": props.get("label"),
                "crown_radius_m": float(props["r"]) if "r" in props else None,
                "needs_check": bool(props.get("check", False)),
                "source": "user",
            }
        )
    return features, places


async def make_meenscharweg(db: AsyncSession, with_yard: bool = True) -> PlayArea:
    """The play area of Meenscharweg 39: polygon, base and address; with the yard and own targets of
    erf.geojson unless `with_yard=False`. No OSM targets (those come from a map refresh)."""
    lat, lon = MEENSCHARWEG_BASE
    play_area = PlayArea(
        name="Speelveld",
        boundary=meenscharweg_polygon(),
        center_lat=lat,
        center_lon=lon,
        address=MEENSCHARWEG_ADDRESS,
        base_lat=lat,
        base_lon=lon,
        radius_m=50,
        warning_margin_m=10,
    )
    db.add(play_area)
    await db.flush()
    if with_yard:
        features, places = yard_features_from_fixture()
        db.add_all(YardFeature(play_area_id=play_area.id, **f) for f in features)
        db.add_all(Place(play_area_id=play_area.id, **p) for p in places)
    await db.commit()
    await db.refresh(play_area)
    return play_area
