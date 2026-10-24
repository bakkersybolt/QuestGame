"""Shared test scenarios: a play area, places and sample answers of Overpass and Nominatim.

Import from here, never from another test file. The samples keep the tests offline: Nominatim and Overpass are
always mocked (e.g. with `httpx.MockTransport`).
"""

import copy
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.play_area import Place, PlayArea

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
