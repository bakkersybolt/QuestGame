"""#12 Metingen: the tiles "Nu" and the timeline (app/services/metrics.py, sprint 6b track B).

The sensor minutes are written directly here (track A fills them from the log)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.models.device import Telemetry
from app.models.game_event import GameEvent, GameEventKind
from app.models.sensor_minute import SensorMinute
from app.schemas.metrics import Resolution
from app.services import metrics
from tests.factories import make_afternoon_with_outing, make_device, make_game_settings

DAY = datetime(2026, 11, 7, tzinfo=UTC)


def at(hour: int, minute: int = 0, second: int = 0) -> datetime:
    return DAY.replace(hour=hour, minute=minute, second=second)


def sensor_minute(device_pk: int, minute: datetime, **overrides: Any) -> SensorMinute:
    fields: dict[str, Any] = {
        "activity": {"s": 10, "w": 40, "r": 10},
        "steps": 50,
        "values": {"gps_sats": {"avg": 8, "min": 7, "max": 9}, "wifi_rssi": None},
        "outdoor_score": 1.0,
        "weather": {"temp_c": 9.8, "humidity": 86},
        **overrides,
    }
    return SensorMinute(device_pk=device_pk, minute=minute, **fields)


async def add_minutes(db, device, count: int, start: datetime, **overrides: Any) -> None:
    db.add_all(sensor_minute(device.id, start + timedelta(minutes=i), **overrides) for i in range(count))
    await db.commit()


# --- Timeline: sensors -----------------------------------------------------------------------------------


async def test_minute_resolution_gives_one_slot_per_minute(db):
    device = await make_device(db)
    await add_minutes(db, device, 3, at(14, 10))
    timeline = await metrics.metrics_timeline(db, at(14), at(15))
    assert timeline.resolution == Resolution.MINUTE
    assert [slot.start for slot in timeline.sensors] == [at(14, 10), at(14, 11), at(14, 12)]
    slot = timeline.sensors[0]
    assert (slot.activity.s, slot.activity.w, slot.activity.r, slot.steps) == (10, 40, 10, 50)
    assert slot.values["gps_sats"] is not None and slot.values["gps_sats"].max == 9
    assert slot.values["wifi_rssi"] is None
    assert slot.weather is not None and slot.weather.temp_c == pytest.approx(9.8)
    assert [s.outdoor_score for s in timeline.derived.outdoor_score] == [1.0, 1.0, 1.0]


@pytest.mark.parametrize(
    ("resolution", "slots"),
    [(Resolution.QUARTER, 2), (Resolution.HOUR, 1), (Resolution.DAY, 1)],
)
async def test_coarse_resolutions_aggregate_the_minutes(db, resolution, slots):
    device = await make_device(db)
    await add_minutes(db, device, 10, at(14, 10), outdoor_score=0.5)
    await add_minutes(
        db, device, 10, at(14, 20), outdoor_score=1.0, values={"gps_sats": {"avg": 2, "min": 1, "max": 3}}
    )
    timeline = await metrics.metrics_timeline(db, at(0), at(23), resolution=resolution)
    assert len(timeline.sensors) == slots
    total_steps = sum(slot.steps for slot in timeline.sensors)
    assert total_steps == 20 * 50
    # Activity stays per minute, so a coarse slot still reads 0-60
    assert all(slot.activity.w == 40 for slot in timeline.sensors)
    if resolution != Resolution.QUARTER:
        stats = timeline.sensors[0].values["gps_sats"]
        assert stats is not None and (stats.avg, stats.min, stats.max) == (5, 1, 9)
        assert timeline.derived.outdoor_score[0].outdoor_score == 0.75


async def test_telemetry_fills_the_keys_the_minutes_lack(db):
    device = await make_device(db)
    await add_minutes(db, device, 1, at(14, 10))
    db.add_all(
        Telemetry(
            device_pk=device.id,
            received_at=at(14, 10, s),
            uptime_ms=s,
            data={"battery_pct": pct, "gps_sats": 0},
        )
        for s, pct in ((5, 80), (35, 78))
    )
    await db.commit()
    timeline = await metrics.metrics_timeline(db, at(14), at(15))
    values = timeline.sensors[0].values
    battery = values["battery_pct"]
    assert battery is not None and (battery.avg, battery.min, battery.max) == (79, 78, 80)
    # gps_sats comes from the log minute, not from the telemetry
    assert values["gps_sats"] is not None and values["gps_sats"].min == 7


async def test_an_empty_period_has_no_slots_but_the_device(db):
    device = await make_device(db)
    await add_minutes(db, device, 3, at(14, 10))
    timeline = await metrics.metrics_timeline(db, at(16), at(17))
    assert timeline.device_id == "comm-1"
    assert timeline.sensors == [] and timeline.derived.outdoor_score == []


async def test_without_device_it_takes_the_linked_communicator(db):
    spare = await make_device(db, "comm-2", last_seen_at=at(16))
    afternoon = await make_afternoon_with_outing(db)
    await add_minutes(db, spare, 1, at(14, 10))
    timeline = await metrics.metrics_timeline(db, at(14), at(15))
    assert timeline.device_id == afternoon.device.device_id
    assert timeline.sensors == []
    other = await metrics.metrics_timeline(db, at(14), at(15), device_id="comm-2")
    assert len(other.sensors) == 1


async def test_an_unknown_device_raises(db):
    with pytest.raises(metrics.DeviceNotFoundError):
        await metrics.metrics_timeline(db, at(14), at(15), device_id="comm-9")


# --- Timeline: derived, game, upcoming ---------------------------------------------------------------------


async def test_the_afternoon_has_three_counting_runs_and_both_outings(db):
    afternoon = await make_afternoon_with_outing(db, with_receiving=True)
    timeline = await metrics.metrics_timeline(db, at(14), at(15))
    runs = timeline.derived.runs
    assert len(runs) == 3 and all(run.counts for run in runs)
    assert all(at(14, 10) <= run.start < run.end <= at(14, 22) for run in runs)
    evaluated, receiving = timeline.derived.outings
    assert evaluated.id == afternoon.outing.id and evaluated.passed is True
    assert evaluated.settings_version == 0 and evaluated.evaluated_at is not None
    assert receiving.status == "receiving" and receiving.evaluated_at is None and receiving.passed is None
    # "log binnen": the chunks arrived at 14:30, after the outing ended; the second outing has no chunks
    assert evaluated.log_received_at == at(14, 30)
    assert receiving.log_received_at is None


async def test_runs_follow_the_active_settings(db):
    await make_afternoon_with_outing(db)
    default_runs = (await metrics.metrics_timeline(db, at(14), at(15))).derived.runs
    # A gap of 200 seconds joins the runs, which are about 3 minutes apart
    await make_game_settings(db, {"max_gap_seconds": 200})
    joined = (await metrics.metrics_timeline(db, at(14), at(15))).derived.runs
    assert len(default_runs) == 3 and len(joined) == 1


async def test_game_state_at_from_and_events_in_the_period(db):
    afternoon = await make_afternoon_with_outing(db)
    timeline = await metrics.metrics_timeline(db, at(14), at(15))
    state = timeline.game.state_at_from
    assert (state.comm_energy, state.open_quest_id, state.mode) == (5, afternoon.quest.id, None)
    kinds = [event.kind for event in timeline.game.events]
    assert kinds == ["energy_changed", "quest_completed", "quest_opened"]
    # 15:00 (the mode change) falls outside [14:00, 15:00)
    later = await metrics.metrics_timeline(db, at(15, 30), at(16))
    assert later.game.state_at_from.mode == "low_energy"
    assert later.game.state_at_from.open_quest_id == afternoon.next_quest.id
    assert later.game.state_at_from.comm_energy == 35


async def test_upcoming_follows_the_series_with_the_settings(db):
    await make_afternoon_with_outing(db)
    await make_game_settings(db, {"series_reward_2": 20})
    timeline = await metrics.metrics_timeline(db, at(14), at(15))
    assert [(u.quest_type, u.reward) for u in timeline.upcoming] == [
        ("stand_still", 20),
        ("run_intervals", 25),
    ]


def test_state_at_handles_a_reset():
    events = [
        GameEvent(player_id=1, occurred_at=at(13), kind=GameEventKind.QUEST_OPENED, quest_id=1),
        GameEvent(player_id=1, occurred_at=at(14), kind=GameEventKind.ONBOARDING_RESET),
    ]
    assert metrics.state_at(events).open_quest_id is None


# --- Now --------------------------------------------------------------------------------------------------


async def test_now_of_the_afternoon(db):
    afternoon = await make_afternoon_with_outing(db)
    afternoon.device.components = {
        "imu": {"state": "ok"},
        "camera": {"state": "missing"},
        "speaker": {"state": "unchecked"},
        "gps": {"state": "error", "detail": "geen antwoord"},
    }
    db.add_all(
        Telemetry(
            device_pk=afternoon.device.id, received_at=at(14, m), uptime_ms=m, data={"battery_pct": pct}
        )
        for m, pct in ((0, 80), (30, 79), (50, 76))
    )
    await db.commit()
    now = await metrics.metrics_now(db)
    assert now.device is not None and now.device.online is True
    assert now.energy is not None and now.energy.value == 35
    assert now.energy.last_change is not None and now.energy.last_change.outing_id == afternoon.outing.id
    assert now.quest is not None and now.quest.id == afternoon.next_quest.id and now.quest.reward == 25
    assert now.battery is not None and now.battery.pct == 76
    # 4 % in 50 minutes: 76 / 4.8 per hour
    assert now.battery.hours_left == pytest.approx(15.8)
    assert (now.sensors.not_ok, now.sensors.first) == (2, "Camera: niet gevonden")


def test_battery_without_fall_has_no_estimate():
    rows = [Telemetry(device_pk=1, received_at=at(14), uptime_ms=0, data={"battery_pct": 90, "x": True})]
    estimate = metrics.battery_estimate(rows)
    assert estimate is not None and estimate.hours_left is None
    assert metrics.battery_estimate([]) is None
