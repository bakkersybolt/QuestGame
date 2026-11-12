"""Cutting and measuring outings (app/services/outings.py): the pure rules, and `measure_outing` /
`chunks_received` on the database. The whole flow through incoming chunks is in test_log_sync.py."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.models.log import LogSession
from app.models.outing import Outing, OutingStatus
from app.services.outdoor_score import Weather
from app.services.outings import (
    MINUTE_S,
    Minute,
    build_minutes,
    chunks_received,
    cut_outings,
    gap_free_end,
    lines_from_chunks,
    measure_lines,
    measure_outing,
    stretches,
)
from tests.factories import (
    load_expected_outings,
    load_log_chunks,
    make_device,
    make_log_session,
    make_outing,
)
from tests.fixtures.log_chunks.make_fixtures import Session
from tests.test_log_sync import send_all

EXPECTED = load_expected_outings()
WEATHER = Weather(**EXPECTED["weather"])


def hours_of(chunks) -> dict[datetime, Weather]:
    boot = chunks[0]["boot_epoch"]
    first = datetime.fromtimestamp(boot, UTC).replace(minute=0, second=0)
    return {first + timedelta(hours=h): WEATHER for h in range(3)}


def minute(index: int, outdoor: bool) -> Minute:
    return Minute(
        index=index,
        first=index * MINUTE_S,
        last=index * MINUTE_S + 59,
        seconds=60,
        counts={"s": 60, "w": 0, "r": 0},
        score=1.0 if outdoor else 0.0,
        weather_used=True,
    )


def pattern(text: str) -> list[Minute]:
    """'o' outdoor, 'i' indoor, '.' missing minute."""
    return [minute(i, char == "o") for i, char in enumerate(text) if char != "."]


def spans(groups) -> list[tuple[int, int, bool]]:
    return [(g.minutes[0].index, g.minutes[-1].index, g.closed) for g in groups]


@pytest.mark.parametrize(
    ("text", "final", "want"),
    [
        ("iiooii", False, [(2, 3, False)]),
        ("iiooiiiii", False, [(2, 3, True)]),  # 5 indoor minutes in a row
        ("iiooiiii", True, [(2, 3, True)]),  # final closes everything
        ("ooiioo", False, [(0, 5, False)]),  # a gap of 2 belongs to it
        ("oooiiioo", False, [(0, 2, True), (6, 7, False)]),  # leader decision: a gap of 3 splits
        ("ooiiiio", False, [(0, 1, True), (6, 6, False)]),  # a gap of 4 too, before the 5 indoor minutes
        ("oo..oo", False, [(0, 5, False)]),  # missing minutes count as indoor
        ("oo...oo", False, [(0, 1, True), (5, 6, False)]),
        ("iiii", False, []),
        ("o", False, [(0, 0, False)]),
    ],
)
def test_cut_outings(text, final, want):
    assert spans(cut_outings(pattern(text), final=final, close_after=5)) == want


@pytest.mark.parametrize(
    ("activity", "code", "want"),
    [
        ("rrrr", "r", [(0, 4)]),
        ("rrwwrr", "r", [(0, 6)]),
        ("rrwwwrr", "r", [(0, 2), (5, 2)]),
        ("ss--ss-s", "s", [(0, 8)]),
        ("wwr", "r", [(2, 1)]),
        ("www", "r", []),
    ],
)
def test_stretches(activity, code, want):
    assert stretches(activity, code) == want


@pytest.mark.parametrize(("seqs", "want"), [([], None), ([0, 1, 2], 2), ([0, 1, 3], 1), ([2, 3, 5], 3)])
def test_gap_free_end(seqs, want):
    assert gap_free_end(seqs) == want


@pytest.mark.parametrize("name", ["afternoon", "partial", "one_run", "go_to_place"])
@pytest.mark.parametrize("with_weather", [True, False])
def test_rules_on_the_sample_log(name, with_weather):
    chunks = load_log_chunks(name)
    lines = lines_from_chunks(chunks[0]["boot_epoch"], chunks)
    minutes = build_minutes(lines, hours_of(chunks) if with_weather else {})
    groups = [g for g in cut_outings(minutes, final=True, close_after=5) if len(g.outdoor) >= 2]
    assert len(groups) == len(EXPECTED[name]["outings"])
    for group, want in zip(groups, EXPECTED[name]["outings"], strict=True):
        measurement = measure_lines(lines, minutes, group.started, group.ended)
        assert len(group.outdoor) == want["outdoor_minutes"]
        assert measurement.weather_used is with_weather
        assert datetime.fromtimestamp(group.started, UTC).isoformat() == want["started_at"].replace(
            "Z", "+00:00"
        )
        assert measurement.outdoor_seconds == want["outdoor_seconds"]
        assert measurement.steps == want["steps"]
        assert [r.model_dump() for r in measurement.runs] == want["runs"]
        assert measurement.min_target_distance_m == want["min_target_distance_m"]


def test_partial_has_the_shed_minute_in_its_timeline():
    chunks = load_log_chunks("partial")
    lines = lines_from_chunks(chunks[0]["boot_epoch"], chunks)
    minutes = build_minutes(lines, {})
    [group] = [g for g in cut_outings(minutes, final=True, close_after=5) if len(g.outdoor) >= 2]
    measurement = measure_lines(lines, minutes, group.started, group.ended)
    assert [m.outdoor_score for m in measurement.timeline][5:8] == [1.0, 0.0, 1.0]
    assert len(measurement.timeline) == 11


def test_longest_still_stretch():
    session = Session("deadbeef", datetime(2026, 11, 9, 9, 0, tzinfo=UTC))
    session.minutes("indoor", 1).minutes("outdoor", 3).minutes("indoor", 5)
    session.put(70, "s" * 20 + "-" + "s" * 10)
    chunks = session.chunks()
    lines = lines_from_chunks(chunks[0]["boot_epoch"], chunks)
    minutes = build_minutes(lines, {})
    [group] = cut_outings(minutes, final=True, close_after=5)
    assert measure_lines(lines, minutes, group.started, group.ended).longest_still_s == 31


def test_a_minute_without_signals_keeps_the_score_before_it():
    chunks = load_log_chunks("one_run")
    for chunk in chunks[3:5]:
        chunk["signals"] = []
    minutes = build_minutes(lines_from_chunks(chunks[0]["boot_epoch"], chunks), {})
    assert [m.score for m in minutes][2:6] == [1.0, 1.0, 1.0, 1.0]


def test_minutes_follow_the_clock_not_the_chunks():
    """A device that booted at :30 sends chunks from :34 to :33; minutes are whole UTC minutes."""
    chunks = load_log_chunks("one_run")
    boot = chunks[0]["boot_epoch"] + 30
    lines = lines_from_chunks(boot, chunks)
    minutes = build_minutes(lines, {})
    assert all(m.index * MINUTE_S <= m.first <= m.last < (m.index + 1) * MINUTE_S for m in minutes)
    assert minutes[0].seconds == 30 and minutes[1].seconds == 60


# --- Database -------------------------------------------------------------------------------------------


async def test_measure_outing_without_session_is_empty(db):
    device = await make_device(db)
    outing = await make_outing(db, device, status=OutingStatus.CLOSED, result=None)
    measurement = await measure_outing(db, outing)
    assert (measurement.outdoor_seconds, measurement.timeline, measurement.weather_used) == (0, [], False)


async def test_measure_outing_and_chunks_received_from_stored_chunks(db, iot):
    """The afternoon chunks stored as they came in, measured for the outing of the fixture (no play area:
    no weather; the score works without it)."""
    device = await make_device(db)
    await send_all(db, iot, device, load_log_chunks("afternoon")[:15])
    [outing] = (await db.scalars(select(Outing))).all()
    assert outing.status == OutingStatus.RECEIVING
    assert await chunks_received(db, outing) == 5  # 14:10 .. 14:14
    log_session = await db.scalar(select(LogSession))
    outing.ended_at = datetime(2026, 11, 7, 14, 13, tzinfo=UTC)
    assert outing.log_session_id == log_session.id
    measurement = await measure_outing(db, outing)
    assert measurement.outdoor_seconds == 180
    assert measurement.weather_used is False
    assert await chunks_received(db, outing) == 3


async def test_chunks_received_counts_only_the_period(db):
    device = await make_device(db)
    log_session = await make_log_session(db, device)
    outing = await make_outing(db, device, log_session=log_session, status=OutingStatus.CLOSED, result=None)
    assert await chunks_received(db, outing) == 0
