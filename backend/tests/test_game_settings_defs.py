"""Game settings definitions (sprint 6b, foundation): the defaults are exactly the old fixed values, the
values flow through the calculations, and the active version is read from `game_settings`."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.iot.handlers import prune_telemetry
from app.models.device import Telemetry
from app.models.log import LogChunk
from app.models.player import Player
from app.models.quest import Quest
from app.services import outdoor_score
from app.services.evaluation import assess, evaluate_outing
from app.services.game_settings_defs import (
    DEFAULT_SETTINGS,
    SETTING_DEFS,
    SETTING_DEFS_BY_KEY,
    GameSettingsValues,
    SettingGroup,
    active_settings,
)
from app.services.log_sync import prune_log_chunks
from app.services.onboarding import link_device
from app.services.outings import Minute, build_minutes, cut_outings, lines_from_chunks, measure_lines
from app.services.quest_catalog import FIRST_CONTACT_ENERGY, ONBOARDING_QUEST_REWARD, ONBOARDING_SERIES
from tests.factories import (
    load_log_chunks,
    make_afternoon_with_outing,
    make_device,
    make_game_settings,
    make_linked_player,
    make_outing,
)
from tests.test_evaluation import measurement, measurement_of, open_quest

# The fixed values of sprint 6, written out: a default that changes breaks this test on purpose
SPRINT_6_VALUES = {
    "sats_full": 6,
    "sats_half": 3,
    "wifi_weak_dbm": -80,
    "temp_max_diff_c": 3.0,
    "humidity_max_diff": 15.0,
    "weight_sats": 0.35,
    "weight_wifi": 0.35,
    "weight_temp": 0.2,
    "weight_humidity": 0.1,
    "outdoor_threshold": 0.5,
    "outing_close_indoor_minutes": 5,
    "max_gap_minutes": 2,
    "min_outdoor_minutes": 2,
    "receiving_idle_minutes": 10,
    "run_tolerance_s": 2,
    "max_gap_seconds": 2,
    "start_comm_energy": 5,
    "onboarding_quest_reward": 30,
    "series_reward_1": 25,
    "series_reward_2": 15,
    "series_reward_3": 25,
    "first_contact_energy": 35,
}


def test_defaults_are_the_values_of_sprint_6():
    assert DEFAULT_SETTINGS.as_dict() == SPRINT_6_VALUES
    assert DEFAULT_SETTINGS.series_rewards == tuple(step.energy_reward for step in ONBOARDING_SERIES)
    assert DEFAULT_SETTINGS.first_contact_energy == FIRST_CONTACT_ENERGY
    assert DEFAULT_SETTINGS.onboarding_quest_reward == ONBOARDING_QUEST_REWARD


def test_every_definition_is_complete_and_in_range():
    assert {d.group for d in SETTING_DEFS} == set(SettingGroup)
    for definition in SETTING_DEFS:
        assert definition.min <= definition.default <= definition.max, definition.key
        assert definition.step > 0 and definition.label and definition.help, definition.key


def test_from_values_fills_in_defaults_and_ignores_unknown_keys():
    values = GameSettingsValues.from_values({"wifi_weak_dbm": -75, "gone": 1})
    assert values.wifi_weak_dbm == -75
    assert values.as_dict() == {**SPRINT_6_VALUES, "wifi_weak_dbm": -75}
    assert isinstance(GameSettingsValues.from_values({"sats_full": 7.0}).sats_full, int)


def test_int_settings_are_ints():
    assert SETTING_DEFS_BY_KEY["wifi_weak_dbm"].is_int
    assert not SETTING_DEFS_BY_KEY["outdoor_threshold"].is_int


async def test_active_settings_without_a_row_is_version_0(db):
    assert await active_settings(db) == (0, DEFAULT_SETTINGS)


async def test_active_settings_reads_the_active_version(db):
    await make_game_settings(db, {"wifi_weak_dbm": -70}, version=1)
    await make_game_settings(db, {"wifi_weak_dbm": -75}, version=2)
    await make_game_settings(db, {"wifi_weak_dbm": -90}, version=3, is_active=False)
    version, values = await active_settings(db)
    assert (version, values.wifi_weak_dbm, values.sats_full) == (2, -75, 6)


# --- The values flow through the calculations --------------------------------------------------------------


def test_outdoor_score_uses_the_settings():
    signal = {"t": 0, "gps_sats": 0, "wifi_rssi": -78}
    stricter = GameSettingsValues.from_values({"wifi_weak_dbm": -75})
    assert outdoor_score.signal_score(signal, None) == 0.0
    assert outdoor_score.signal_score(signal, None, stricter) == pytest.approx(0.25)
    assert not outdoor_score.is_outdoor(0.4)
    assert outdoor_score.is_outdoor(0.4, GameSettingsValues.from_values({"outdoor_threshold": 0.4}))


def _minutes(text: str, cfg: GameSettingsValues = DEFAULT_SETTINGS) -> list[Minute]:
    return [
        Minute(
            i,
            i * 60,
            i * 60 + 59,
            60,
            {"s": 60, "w": 0, "r": 0},
            1.0 if c == "o" else 0.0,
            True,
            cfg.outdoor_threshold,
        )
        for i, c in enumerate(text)
    ]


def test_cut_outings_uses_the_gap_setting():
    wider = GameSettingsValues.from_values({"max_gap_minutes": 3})
    assert len(cut_outings(_minutes("oooiiioo"), final=True, close_after=5)) == 2
    assert len(cut_outings(_minutes("oooiiioo"), final=True, close_after=5, cfg=wider)) == 1


def test_build_and_measure_use_the_settings():
    chunks = load_log_chunks("afternoon")
    lines = lines_from_chunks(chunks[0]["boot_epoch"], chunks)
    strict = GameSettingsValues.from_values({"outdoor_threshold": 1.0, "max_gap_seconds": 0})
    default_minutes = build_minutes(lines, {})
    strict_minutes = build_minutes(lines, {}, strict)
    assert sum(m.outdoor for m in strict_minutes) < sum(m.outdoor for m in default_minutes)
    start, end = default_minutes[0].first, default_minutes[-1].last + 1
    assert len(measure_lines(lines, default_minutes, start, end).runs) == 3
    # Without gaps the first run (with a gap of 1 s) falls apart
    assert len(measure_lines(lines, default_minutes, start, end, strict).runs) == 4


def test_assess_uses_the_run_tolerance():
    m = measurement(runs=[(0, 17), (30, 17), (60, 17)])
    assert assess("run_intervals", {"runs": 3, "seconds": 20}, m).fraction == 0
    loose = GameSettingsValues.from_values({"run_tolerance_s": 3})
    assert assess("run_intervals", {"runs": 3, "seconds": 20}, m, loose).fraction == 1


async def test_evaluation_remembers_the_settings_version_and_uses_its_values(db, iot):
    await make_game_settings(db, {"first_contact_energy": 30, "series_reward_1": 40}, version=4)
    player, device = await make_linked_player(db)
    outing = await make_outing(db, device, quest=await open_quest(db, player), status="closed", result=None)
    result = await evaluate_outing(db, iot, outing, measurement_of("afternoon"), first_time=True)
    assert result.settings_version == 4
    step_1 = await open_quest(db, player)
    assert (step_1.quest_type, step_1.energy_reward) == ("be_outside", 40)


async def test_evaluation_with_given_settings(db, iot):
    afternoon = await make_afternoon_with_outing(db)
    result = await evaluate_outing(
        db,
        iot,
        afternoon.outing,
        measurement_of("afternoon"),
        first_time=False,
        game_settings=(7, DEFAULT_SETTINGS),
    )
    assert result.settings_version == 7


async def test_linking_uses_the_start_energy_and_reward(db):
    await make_game_settings(db, {"start_comm_energy": 10, "onboarding_quest_reward": 20})
    player = Player(name="Speler")
    db.add(player)
    await db.commit()
    await link_device(db, await make_device(db), player)
    quest = await db.scalar(select(Quest).where(Quest.player_id == player.id))
    assert (player.comm_energy, quest.energy_reward) == (10, 20)


# --- No time limit -----------------------------------------------------------------------------------------


def test_keep_days_default_to_forever(monkeypatch):
    monkeypatch.delenv("LOG_KEEP_DAYS", raising=False)
    monkeypatch.delenv("TELEMETRY_KEEP_DAYS", raising=False)
    fresh = Settings(_env_file=None)
    assert (fresh.LOG_KEEP_DAYS, fresh.TELEMETRY_KEEP_DAYS) == (0, 0)
    assert not hasattr(fresh, "OUTING_CLOSE_INDOOR_MINUTES")


async def test_keep_days_0_removes_nothing(db):
    afternoon = await make_afternoon_with_outing(db)
    old = datetime(2020, 1, 1, tzinfo=UTC)
    db.add(Telemetry(device_pk=afternoon.device.id, received_at=old, uptime_ms=1, data={}))
    await db.commit()
    later = datetime.now(UTC) + timedelta(days=3650)
    assert await prune_log_chunks(db, 0, now=later) == 0
    assert await prune_telemetry(db, 0) == 0
    assert await db.scalar(select(func.count(LogChunk.id))) == 28
    assert await db.scalar(select(func.count(Telemetry.id))) == 1
