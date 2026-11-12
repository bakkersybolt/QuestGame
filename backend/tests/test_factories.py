"""The scenarios in tests/factories.py fit the fixtures they are meant for: Meenscharweg, and (sprint 6) log
sessions and outings."""

import pytest
from shapely.geometry import Point, shape
from sqlalchemy import select

from app.models.outing import OutingResult, OutingStatus
from app.models.quest import Quest
from app.schemas.play_area import PlaceKind
from app.schemas.yard_feature import YardFeatureCreate
from app.services import geometry
from tests.factories import (
    load_fixture,
    make_device,
    make_linked_player,
    make_log_session,
    make_outing,
    meenscharweg_polygon,
    yard_features_from_fixture,
)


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


# --- Log sessions and outings (sprint 6) -------------------------------------------------------------------


async def test_make_log_session_and_outing(db):
    player, device = await make_linked_player(db)
    quest = (await db.scalars(select(Quest))).one()
    session = await make_log_session(db, device)
    assert (session.session_id, session.boot_epoch) == ("3f9a1c2e", 1794059996)
    outing = await make_outing(db, device, quest=quest, log_session=session)
    result = await db.scalar(select(OutingResult).where(OutingResult.outing_id == outing.id))
    assert outing.status == OutingStatus.EVALUATED and outing.ended_at is not None
    assert (result.energy_gained, result.fraction, result.passed) == (30, 1.0, True)
    assert len(result.timeline) == 12 and len(result.runs) == 3


async def test_make_outing_receiving_and_without_quest(db):
    device = await make_device(db)
    receiving = await make_outing(db, device, status=OutingStatus.RECEIVING)
    assert receiving.ended_at is None
    assert await db.scalar(select(OutingResult).where(OutingResult.outing_id == receiving.id)) is None
    free = await make_outing(db, device, result={"weather_used": False})
    result = await db.scalar(select(OutingResult).where(OutingResult.outing_id == free.id))
    assert (result.passed, result.energy_gained, result.details, result.weather_used) == (None, 0, [], False)
    no_time = await make_log_session(
        db, device, "0f1e2d3c", boot_epoch=None, started_at=None, last_line_at=None
    )
    assert no_time.started_at is None
