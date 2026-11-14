"""Contract of GET /api/v1/metrics/now and /metrics/timeline (owner: track B, sprint 6b).

The shape of the answers (frontend/src/test/fixtures/metrics.ts) and the error code table of the
build plan."""

from datetime import UTC, datetime, timedelta

import pytest

from app.schemas.metrics import MetricsNowRead, Resolution, TimelineRead, default_resolution
from tests.factories import make_afternoon_with_outing, make_device

NOW = "/api/v1/metrics/now"
TIMELINE = "/api/v1/metrics/timeline"
PERIOD = {"from": "2026-11-14T12:00:00Z", "to": "2026-11-14T13:00:00Z"}
AFTERNOON = {"from": "2026-11-07T14:00:00Z", "to": "2026-11-07T15:00:00Z"}


async def test_now_without_anything_is_empty(client):
    response = await client.get(NOW)
    assert response.status_code == 200
    assert response.json() == {
        "device": None,
        "energy": None,
        "quest": None,
        "battery": None,
        "sensors": {"not_ok": 0, "first": None},
    }


async def test_now_after_the_afternoon_has_the_shape_of_the_fixture(client, db):
    await make_afternoon_with_outing(db)
    response = await client.get(NOW)
    assert response.status_code == 200
    body = MetricsNowRead.model_validate(response.json())
    assert body.device is not None and body.device.device_id == "comm-1"
    assert body.energy is not None and body.energy.value == 35
    assert body.energy.last_change is not None and body.energy.last_change.energy_after == 35
    assert body.quest is not None and (body.quest.series_step, body.quest.series_total) == (1, 3)


async def test_timeline_without_measurements(client):
    response = await client.get(TIMELINE, params=PERIOD)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"from", "to", "resolution", "device_id", "sensors", "derived", "game", "upcoming"}
    assert body["from"] == "2026-11-14T12:00:00Z"
    assert body["resolution"] == "minute"
    assert body["sensors"] == []
    assert body["derived"] == {"outdoor_score": [], "runs": [], "outings": []}
    assert body["game"] == {
        "state_at_from": {"comm_energy": None, "open_quest_id": None, "mode": None},
        "events": [],
    }


async def test_timeline_of_the_afternoon(client, db):
    await make_afternoon_with_outing(db, with_receiving=True)
    response = await client.get(TIMELINE, params=AFTERNOON)
    assert response.status_code == 200
    body = TimelineRead.model_validate(response.json())
    assert body.device_id == "comm-1"
    assert [o.status for o in body.derived.outings] == ["evaluated", "receiving"]
    assert body.game.state_at_from.comm_energy == 5
    assert [u.quest_type for u in body.upcoming] == ["stand_still", "run_intervals"]


async def test_timeline_of_an_unknown_device_is_404(client, db):
    await make_device(db)
    response = await client.get(TIMELINE, params={**PERIOD, "device": "comm-9"})
    assert response.status_code == 404
    assert response.json()["detail"] == "Deze communicator bestaat niet meer."


@pytest.mark.parametrize(
    "params",
    [
        {},
        {**PERIOD, "resolution": "week"},
        {"from": "gisteren", "to": "x"},
        {"from": PERIOD["to"], "to": PERIOD["from"]},
        {"from": PERIOD["from"], "to": PERIOD["from"]},
    ],
)
async def test_timeline_refuses_a_wrong_query(client, params):
    assert (await client.get(TIMELINE, params=params)).status_code == 422


@pytest.mark.parametrize(
    ("hours", "resolution"),
    [
        (1, "minute"),
        (24, "minute"),
        (25, "15m"),
        (24 * 7, "15m"),
        (24 * 8, "hour"),
        (24 * 31, "hour"),
        (24 * 32, "day"),
    ],
)
def test_default_resolution(hours, resolution):
    start = datetime(2026, 11, 1, tzinfo=UTC)
    assert default_resolution(start, start + timedelta(hours=hours)) == Resolution(resolution)
