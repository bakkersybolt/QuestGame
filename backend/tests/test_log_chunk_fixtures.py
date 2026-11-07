"""The sample log in tests/fixtures/log_chunks/ (sprint 6): valid against the contract, up to date with its
generator, and `expected.json` agrees with the rules of the build plan.

The rules are recalculated here from the chunks alone (outdoor score per minute, outings with gaps, runs with
gaps, evaluation), independent of what make_fixtures.py put in. This is a check of the test data, not the
implementation of track A: that one must give the same answers on these fixtures.
"""

import json
from datetime import UTC, datetime
from typing import Any

import pytest

from app.iot import contract
from tests.factories import (
    LOG_CHUNK_FIXTURES,
    load_expected_outings,
    load_log_chunks,
    log_chunk_payload,
)
from tests.fixtures.log_chunks import make_fixtures

EXPECTED = load_expected_outings()
NAMES = list(make_fixtures.SCENARIOS)
MQTT_OUT_BUFFER = 2048  # firmware/src/mqtt_link.cpp
FIRMWARE_CHUNK_BUFFER = 1536  # LOG_CHUNK_PAYLOAD_SIZE in firmware/lib/contract/src/messages.h


# --- The rules of the build plan (Besluiten), written out ---------------------------------------------------


def signal_score(signal: dict[str, Any], weather: dict[str, float] | None) -> float:
    sats = signal.get("gps_sats") or 0
    sats_term = 1.0 if sats >= 6 else 0.5 if sats >= 3 else 0.0
    rssi = signal.get("wifi_rssi")
    wifi_term = 1.0 if rssi is None else 0.5 if rssi < -80 else 0.0
    if weather is None:
        return 0.5 * sats_term + 0.5 * wifi_term
    temp_term = 1.0 if abs(signal["temp_c"] - weather["temp_c"]) <= 3 else 0.0
    humidity_term = 1.0 if abs(signal["humidity"] - weather["humidity"]) <= 15 else 0.0
    return 0.35 * sats_term + 0.35 * wifi_term + 0.2 * temp_term + 0.1 * humidity_term


def minute_scores(chunks: list[dict[str, Any]], weather: dict[str, float] | None) -> list[float]:
    """One score per chunk (the fixtures have one chunk per real minute): the mean of its signals."""
    return [sum(signal_score(s, weather) for s in c["signals"]) / len(c["signals"]) for c in chunks]


def stretches(activity: str, code: str, max_gap: int = 2) -> list[tuple[int, int]]:
    """(start, duration) of runs of `code`, gaps of at most `max_gap` other seconds included."""
    found: list[tuple[int, int]] = []
    start = last = None
    for i, char in enumerate(activity):
        if char != code:
            continue
        if start is not None and last is not None and i - last - 1 <= max_gap:
            last = i
            continue
        if start is not None and last is not None:
            found.append((start, last - start + 1))
        start = last = i
    if start is not None and last is not None:
        found.append((start, last - start + 1))
    return found


def derive_outings(chunks: list[dict[str, Any]], weather: dict[str, float] | None) -> list[dict[str, Any]]:
    if chunks[0]["boot_epoch"] is None:
        return []  # a session without clock time does not count
    scores = minute_scores(chunks, weather)
    outdoor = [score >= 0.5 for score in scores]
    groups: list[list[int]] = []
    indoor_run = 0
    for minute, is_out in enumerate(outdoor):
        if is_out:
            if groups and indoor_run <= 2 and groups[-1][-1] == minute - indoor_run - 1:
                groups[-1].append(minute)
            else:
                groups.append([minute])
            indoor_run = 0
        else:
            indoor_run += 1
    activity = "".join(c["activity"] for c in chunks)
    steps = [n for c in chunks for n in c["steps"]]
    start_of = [c["boot_epoch"] + c["start_ms"] // 1000 for c in chunks]
    result = []
    for group in groups:
        first_minute, last_minute = group[0], group[-1]
        # Closed after 5 indoor minutes in a row (the fixtures always end like that)
        assert outdoor[last_minute + 1 : last_minute + 6] == [False] * 5
        if len(group) < 2:
            continue
        first, last = first_minute * 60, (last_minute + 1) * 60
        span = activity[first:last]
        result.append(
            {
                "started_at": start_of[first_minute],
                "ended_at": start_of[last_minute] + 60,
                "outdoor_minutes": len(group),
                "steps": sum(steps[first:last]),
                "runs": [{"start_s": s, "duration_s": d} for s, d in stretches(span, "r")],
                "longest_still_s": max((d for _, d in stretches(span, "s")), default=0),
                "min_target_distance_m": min(
                    (
                        s["target_distance_m"]
                        for c in chunks[first_minute : last_minute + 1]
                        for s in c["signals"]
                        if "target_distance_m" in s
                    ),
                    default=None,
                ),
            }
        )
    return result


def stamp(value: str) -> int:
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC).timestamp())


# --- The files ----------------------------------------------------------------------------------------------


def test_files_are_up_to_date_with_the_generator():
    for name, content in make_fixtures.files().items():
        on_disk = (LOG_CHUNK_FIXTURES / name).read_text(encoding="utf-8")
        assert on_disk == content, f"{name}: run make_fixtures.py again"


@pytest.mark.parametrize("name", NAMES)
def test_every_chunk_is_valid_against_the_contract(name):
    chunks = load_log_chunks(name)
    session_ids = {c["session_id"] for c in chunks}
    assert len(session_ids) == 1
    for index, raw in enumerate(chunks):
        chunk = contract.LogChunk.model_validate(raw)
        assert chunk.seq == index
        assert chunk.start_ms == chunks[0]["start_ms"] + index * 60_000
        assert chunk.boot_epoch == chunks[0]["boot_epoch"]
        assert len(chunk.signals) == -(-chunk.seconds // contract.LOG_SIGNAL_INTERVAL_S)
        assert all("lat" not in s and "lon" not in s for s in raw["signals"])  # privacy
        size = len(json.dumps(raw, separators=(",", ":")).encode())
        assert size < FIRMWARE_CHUNK_BUFFER < MQTT_OUT_BUFFER, f"{name} seq {index}: {size} B"


@pytest.mark.parametrize("name", NAMES)
def test_header_of_expected(name):
    chunks = load_log_chunks(name)
    entry = EXPECTED[name]
    assert entry["session_id"] == chunks[0]["session_id"]
    assert entry["boot_epoch"] == chunks[0]["boot_epoch"]
    assert entry["chunks"] == len(chunks)
    assert entry["seconds"] == sum(len(c["activity"]) for c in chunks)


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("with_weather", [True, False])
def test_expected_outings_follow_the_rules(name, with_weather):
    weather = EXPECTED["weather"] if with_weather else None
    derived = derive_outings(load_log_chunks(name), weather)
    expected = EXPECTED[name]["outings"]
    assert len(derived) == len(expected)
    for got, want in zip(derived, expected, strict=True):
        assert got["started_at"] == stamp(want["started_at"])
        assert got["ended_at"] == stamp(want["ended_at"])
        assert got["outdoor_minutes"] == want["outdoor_minutes"]
        assert want["outdoor_seconds"] == want["outdoor_minutes"] * 60
        assert got["steps"] == want["steps"]
        assert got["runs"] == want["runs"]
        assert got["min_target_distance_m"] == want["min_target_distance_m"]


@pytest.mark.parametrize("name", NAMES)
def test_expected_evaluation_follows_the_rules(name):
    for outing in EXPECTED[name]["outings"]:
        quest = outing["quest"]
        params = quest["params"]
        if quest["quest_type"] == "run_intervals":
            valid = [r for r in outing["runs"] if r["duration_s"] >= params["seconds"] - 2]
            assert outing["valid_runs"] == len(valid)
            fraction = min(len(valid), params["runs"]) / params["runs"]
        elif quest["quest_type"] == "go_to_place":
            fraction = 1.0 if outing["min_target_distance_m"] <= params["radius_m"] else 0.0
        else:
            pytest.fail(f"no rule for {quest['quest_type']} in this test")
        assert outing["fraction"] == pytest.approx(fraction, abs=1e-4)
        assert outing["energy_gained"] == round(quest["energy_reward"] * fraction)
        assert outing["passed"] is (fraction == 1.0)


# --- What the scenarios are for (build plan sprint 6, "Klaar als" and Fixtures) -----------------------------


def _only_outing(name: str) -> dict[str, Any]:
    [outing] = EXPECTED[name]["outings"]
    return outing


def test_afternoon_is_12_minutes_outside_with_3_runs_of_22_s():
    outing = _only_outing("afternoon")
    assert outing["outdoor_minutes"] == 12
    assert [r["duration_s"] for r in outing["runs"]] == [22, 22, 22]
    assert (outing["fraction"], outing["energy_gained"]) == (1.0, 30)
    assert len(load_log_chunks("afternoon")[-1]["activity"]) == 40  # the last chunk is shorter


def test_partial_gives_2_of_3_runs_and_25_percent():
    outing = _only_outing("partial")
    assert [r["duration_s"] for r in outing["runs"]] == [18, 25, 15]
    assert outing["valid_runs"] == 2
    assert outing["fraction"] == pytest.approx(2 / 3, abs=1e-4)
    assert 5 + outing["energy_gained"] == 25  # Klaar als, step 1
    # The shed minute is a gap: 10 outdoor minutes in an outing of 11
    assert outing["outdoor_minutes"] == 10
    assert stamp(outing["ended_at"]) - stamp(outing["started_at"]) == 11 * 60


def test_one_run_finishes_the_follow_up_to_35_percent():
    outing = _only_outing("one_run")
    assert outing["valid_runs"] == 1 and outing["quest"]["params"] == {"runs": 1, "seconds": 20}
    assert 25 + outing["energy_gained"] == 35


def test_go_to_place_comes_within_the_radius():
    outing = _only_outing("go_to_place")
    assert outing["min_target_distance_m"] == 6 <= outing["quest"]["params"]["radius_m"]
    assert outing["runs"] == []


def test_no_time_counts_for_no_outing():
    chunks = load_log_chunks("no_time")
    assert all(c["boot_epoch"] is None for c in chunks)
    assert "r" in "".join(c["activity"] for c in chunks)
    assert EXPECTED["no_time"]["outings"] == []


def test_the_generator_builds_other_afternoons():
    """Track D (simulator) builds its scenarios with the same Session, e.g. a still stretch of 30 s."""
    session = make_fixtures.Session("deadbeef", datetime(2026, 11, 9, 9, 0, tzinfo=UTC))
    session.minutes("indoor", 2).minutes("outdoor", 3).minutes("indoor", 5)
    session.put(2 * 60 + 10, "s" * 31)
    chunks = session.chunks(first_seq=7)
    assert [c["seq"] for c in chunks][:2] == [7, 8]
    [outing] = derive_outings(chunks, None)
    assert outing["longest_still_s"] >= 31


# --- Factories ----------------------------------------------------------------------------------------------


def test_log_chunk_payload_is_the_first_afternoon_chunk_with_overrides():
    chunk = json.loads(log_chunk_payload())
    assert chunk == load_log_chunks("afternoon")[0]
    changed = json.loads(log_chunk_payload(seq=5, boot_epoch=None))
    assert (changed["seq"], changed["boot_epoch"]) == (5, None)
    contract.LogChunk.model_validate(changed)
