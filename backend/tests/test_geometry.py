"""The boundary check (shapely): valid polygon, one ring, ≥3 points, no self-crossing, WGS84, ≤ 25 km²."""

import pytest

from app.services import geometry
from tests.factories import POINT_INSIDE, POINT_OUTSIDE, SQUARE_CENTER, square


def polygon(*points: tuple[float, float]) -> dict:
    return {"type": "Polygon", "coordinates": [[list(p) for p in points]]}


def test_square_is_valid_and_closed():
    clean = geometry.validate_boundary(square())
    assert clean == square()


def test_an_open_ring_is_closed():
    ring = square()["coordinates"][0][:-1]
    clean = geometry.validate_boundary({"type": "Polygon", "coordinates": [ring]})
    assert clean["coordinates"][0][0] == clean["coordinates"][0][-1]
    assert len(clean["coordinates"][0]) == 5


def test_area_of_the_square_is_about_200_by_200_m():
    area = geometry.area_m2(geometry.to_shape(square()))
    assert 35_000 < area < 42_000


@pytest.mark.parametrize(
    ("boundary", "reason"),
    [
        (polygon((5.12, 52.09), (5.13, 52.10), (5.12, 52.09)), "3 verschillende punten"),
        (
            polygon((5.12, 52.09), (5.13, 52.10), (5.13, 52.09), (5.12, 52.10), (5.12, 52.09)),
            "snijdt zichzelf",
        ),
        (polygon((5.0, 52.0), (5.1, 52.0), (5.2, 52.0)), "snijdt zichzelf"),  # no area at all
        (polygon((5.0, 52.0), (5.1, 52.0), (5.1, 95.0)), "buiten de wereldkaart"),
        (polygon((185.0, 52.0), (5.1, 52.0), (5.1, 52.1)), "buiten de wereldkaart"),
        (polygon((5.0, 52.0), (5.1, 52.0), (5.1, 52.1), (5.0, 52.1)), "te groot"),
        ({"type": "Polygon", "coordinates": []}, "precies één rand"),
        (
            {"type": "Polygon", "coordinates": [square()["coordinates"][0], square()["coordinates"][0]]},
            "precies één rand",
        ),
        ({"type": "Point", "coordinates": [5.1, 52.0]}, "veelhoek"),
    ],
    ids=["two-points", "bow-tie", "flat", "lat-range", "lon-range", "too-big", "no-ring", "hole", "point"],
)
def test_invalid_boundaries_have_a_dutch_reason(boundary, reason):
    with pytest.raises(ValueError, match=reason):
        geometry.validate_boundary(boundary)


def test_just_under_25_km2_is_allowed():
    # 0.07° lon x 0.045° lat at 52° N ≈ 4.8 km x 5.0 km ≈ 24 km²
    geometry.validate_boundary(polygon((5.0, 52.0), (5.07, 52.0), (5.07, 52.045), (5.0, 52.045)))


def test_centroid_is_lat_lon():
    lat, lon = geometry.centroid(square())
    assert lat == pytest.approx(SQUARE_CENTER["lat"])
    assert lon == pytest.approx(SQUARE_CENTER["lon"])


def test_contains_inside_outside_and_on_the_edge():
    assert geometry.contains(square(), **POINT_INSIDE)
    assert not geometry.contains(square(), **POINT_OUTSIDE)
    # `covers`: a point on the boundary counts as inside
    assert geometry.contains(square(), lat=52.0898, lon=5.1210)
    assert geometry.contains(square(), lat=52.0898, lon=5.1200)
