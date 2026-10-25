"""The Meenscharweg scenario in tests/factories.py fits the fixtures it is meant for."""

import pytest
from shapely.geometry import Point, shape

from app.schemas.play_area import PlaceKind
from app.schemas.yard_feature import YardFeatureCreate
from app.services import geometry
from tests.factories import load_fixture, meenscharweg_polygon, yard_features_from_fixture


def test_polygon_is_a_valid_boundary():
    assert geometry.validate_boundary(meenscharweg_polygon()) == meenscharweg_polygon()


def test_polygon_holds_all_expected_targets():
    polygon = shape(meenscharweg_polygon())
    pois = load_fixture("expected_playfield.json")["pois"]
    assert len(pois) == 10
    for poi in pois:
        assert polygon.covers(Point(poi["lon"], poi["lat"])), poi["label"]


def test_polygon_holds_the_whole_yard():
    polygon = shape(meenscharweg_polygon())
    for item in load_fixture("erf.geojson")["features"]:
        assert polygon.covers(shape(item["geometry"])), item["properties"]


def test_yard_fixture_converts_to_valid_features_and_targets():
    features, places = yard_features_from_fixture()
    assert len(features) == 31 and len(places) == 9
    for feature in features:
        YardFeatureCreate.model_validate(
            {k: feature[k] for k in ("kind", "geometry", "label", "crown_radius_m", "needs_check")}
        )
    assert {p["kind"] for p in places} <= set(PlaceKind)
    assert sum(f["needs_check"] for f in features) == 2


@pytest.mark.parametrize(
    "name", ["osm_raw.json", "erf.geojson", "expected_playfield.json", "pdok_locatieserver.json"]
)
def test_fixtures_load_as_fresh_copies(name):
    first = load_fixture(name)
    first.clear()
    assert load_fixture(name)
