"""The shared core of the game map (`app/services/playfield/projection.py`): projection, distance and
direction, the circle and its zones. Checked against `expected_playfield.json` from the brainstorm."""

import math

import pytest
from shapely.geometry import Point, shape

from app.schemas.play_area import CircleZone, CompassDirection
from app.services.playfield.projection import (
    LocalProjection,
    bearing_from_xy,
    circle_polygon,
    circle_zone,
    distance_and_bearing,
)
from tests.factories import MEENSCHARWEG_BASE, load_fixture

# The prototype writes Dutch directions; the API uses English ones
DUTCH = {"N": "N", "NO": "NE", "O": "E", "ZO": "SE", "Z": "S", "ZW": "SW", "W": "W", "NW": "NW"}


def test_projection_round_trip():
    projection = LocalProjection(*MEENSCHARWEG_BASE)
    lat, lon = 52.9852896, 5.8639151
    x, y = projection.to_xy(lat, lon)
    assert x > 0 and y < 0  # east and north (y points south, as in SVG)
    assert projection.to_latlon(x, y) == pytest.approx((lat, lon), abs=1e-12)
    assert projection.to_xy(*MEENSCHARWEG_BASE) == (0.0, 0.0)


@pytest.mark.parametrize("poi", load_fixture("expected_playfield.json")["pois"], ids=lambda p: p["label"])
def test_distance_and_bearing_match_the_prototype(poi):
    distance_m, bearing_deg, direction = distance_and_bearing(MEENSCHARWEG_BASE, (poi["lat"], poi["lon"]))
    assert distance_m == pytest.approx(poi["distance_m"], abs=0.05)
    assert bearing_deg == poi["bearing_deg"]
    assert direction == CompassDirection(DUTCH[poi["direction"]])


@pytest.mark.parametrize(
    ("deg", "expected"),
    [(0, "N"), (22.4, "N"), (22.6, "NE"), (90, "E"), (180, "S"), (247.4, "SW"), (292.6, "NW"), (337.6, "N")],
)
def test_sectors_of_45_degrees(deg, expected):
    rad = math.radians(deg)
    _, direction = bearing_from_xy(math.sin(rad), -math.cos(rad))
    assert direction == CompassDirection(expected)


def test_bearing_is_whole_degrees_below_360():
    bearing, direction = bearing_from_xy(-0.001, -10)  # just west of north: 359.99...
    assert (bearing, direction) == (0, CompassDirection.N)


def test_circle_polygon_matches_the_prototype_and_radius():
    circle = circle_polygon(MEENSCHARWEG_BASE, 50)
    ring = circle["coordinates"][0]
    expected = load_fixture("expected_playfield.json")["boundary"]["coordinates"][0]
    assert circle["type"] == "Polygon"
    assert len(ring) == 65 and ring[0] == ring[-1]
    for (lon, lat), (exp_lon, exp_lat) in zip(ring, expected, strict=True):
        assert (lon, lat) == pytest.approx((exp_lon, exp_lat), abs=1e-6)
    for lon, lat in ring[:-1]:
        assert distance_and_bearing(MEENSCHARWEG_BASE, (lat, lon))[0] == pytest.approx(50, abs=0.05)
    assert shape(circle).is_valid
    assert shape(circle).contains(Point(MEENSCHARWEG_BASE[1], MEENSCHARWEG_BASE[0]))


@pytest.mark.parametrize(
    ("distance", "zone"),
    [
        (0, "inside"),
        (40, "inside"),
        (40.01, "warning"),
        (50, "warning"),
        (50.01, "outside"),
        (500, "outside"),
    ],
)
def test_circle_zone(distance, zone):
    assert circle_zone(distance, radius_m=50, margin_m=10) == CircleZone(zone)
