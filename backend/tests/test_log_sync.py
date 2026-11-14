"""Receiving the log (app/services/log_sync.py): storing, duplicates, the ack, sessions, and the outings that
the sample log in tests/fixtures/log_chunks/ must give (expected.json), also out of order and without weather.

`evaluate_outing` (track B) is replaced by `FakeEvaluation`, which writes the measurement as the result.
"""

import json
import random
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import func, select

from app.iot import contract
from app.models.device import Device
from app.models.log import LogChunk, LogSession
from app.models.outing import Outing, OutingResult, OutingStatus
from app.models.quest import Quest, QuestStatus
from app.schemas.outing import OutingMeasurement
from app.services import evaluation
from app.services.console_events import console_listener
from app.services.log_sync import (
    RECEIVING_IDLE_MINUTES,
    close_idle_outings,
    handle_log_chunk,
    prune_log_chunks,
    publish_chunk_ack,
    store_chunk,
    sync_state,
)
from app.services.weather import weather_client
from tests.factories import load_expected_outings, load_log_chunks, make_linked_player, make_play_area

EXPECTED = load_expected_outings()
WEATHER = EXPECTED["weather"]
RECEIVED_AT = datetime(2026, 11, 7, 18, 0, tzinfo=UTC)


# --- Helpers (also used by test_handlers_log_chunk.py and test_outings.py) ----------------------------------


class FakeEvaluation:
    """Stands in for evaluate_outing: stores the measurement as the result and sets the outing evaluated."""

    def __init__(self) -> None:
        self.calls: list[tuple[int, OutingMeasurement, bool]] = []
        self.fail = False

    async def __call__(self, db, iot, outing, measurement, *, first_time):
        self.calls.append((outing.id, measurement, first_time))
        if self.fail:
            raise RuntimeError("test: evaluation fails")
        result = await db.scalar(select(OutingResult).where(OutingResult.outing_id == outing.id))
        fields: dict[str, Any] = {
            "outdoor_seconds": measurement.outdoor_seconds,
            "steps": measurement.steps,
            "runs": [run.model_dump() for run in measurement.runs],
            "details": [],
            "timeline": [minute.model_dump() for minute in measurement.timeline],
            "weather_used": measurement.weather_used,
        }
        if result is None:
            result = OutingResult(outing_id=outing.id, passed=None, energy_gained=0, fraction=None, **fields)
            db.add(result)
        else:
            for key, value in fields.items():
                setattr(result, key, value)
        outing.status = OutingStatus.EVALUATED
        await db.commit()
        return result

    def measurements(self, first_time: bool = True) -> list[OutingMeasurement]:
        return [m for _, m, first in self.calls if first is first_time]


@pytest.fixture
def fake_evaluation(monkeypatch) -> FakeEvaluation:
    fake = FakeEvaluation()
    monkeypatch.setattr(evaluation, "evaluate_outing", fake)
    return fake


class OpenMeteo:
    """Open-Meteo in a test: the weather of expected.json every hour, or failing (`fail = True`)."""

    def __init__(self) -> None:
        self.fail = False
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.fail:
            return httpx.Response(503)
        day = request.url.params["start_date"]
        return httpx.Response(
            200,
            json={
                "hourly": {
                    "time": [f"{day}T{hour:02d}:00" for hour in range(24)],
                    "temperature_2m": [WEATHER["temp_c"]] * 24,
                    "relative_humidity_2m": [WEATHER["humidity"]] * 24,
                }
            },
        )


@pytest.fixture(autouse=True)
def open_meteo() -> Iterator[OpenMeteo]:
    """Every test here: Open-Meteo answers the fixture weather; never online."""
    meteo = OpenMeteo()
    weather_client.reset()
    weather_client.transport = httpx.MockTransport(meteo)
    yield meteo
    weather_client.transport = None
    weather_client.reset()


async def linked(db) -> tuple[Any, Device]:
    """A play area and a linked player with the first quest open (run_intervals 3 x 20 s)."""
    await make_play_area(db)
    player, device = await make_linked_player(db)
    return player, device


async def send(db, iot, device: Device, raw: dict[str, Any], now: datetime = RECEIVED_AT) -> None:
    chunk = contract.LogChunk.model_validate(raw)
    await handle_log_chunk(db, iot, device, chunk, json.loads(json.dumps(raw)), now)


async def send_all(
    db, iot, device: Device, chunks: list[dict[str, Any]], start: datetime = RECEIVED_AT
) -> None:
    for i, raw in enumerate(chunks):
        await send(db, iot, device, raw, start + timedelta(seconds=i))


async def outings_of(db) -> list[Outing]:
    return list((await db.scalars(select(Outing).order_by(Outing.started_at))).all())


def stamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def utc(moment: datetime | None) -> datetime | None:
    return None if moment is None else moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def assert_matches(outing: Outing, measurement: OutingMeasurement, want: dict[str, Any]) -> None:
    assert utc(outing.started_at) == stamp(want["started_at"])
    assert utc(outing.ended_at) == stamp(want["ended_at"])
    assert measurement.outdoor_seconds == want["outdoor_seconds"]
    assert measurement.steps == want["steps"]
    assert [run.model_dump() for run in measurement.runs] == want["runs"]
    assert measurement.min_target_distance_m == want["min_target_distance_m"]


def acks(iot) -> list[tuple[str, int]]:
    result = []
    for topic, payload, qos, retain in iot.broker.published:
        if contract.parse_topic(topic) == ("comm-1", contract.KIND_LOG_CHUNK_ACK):
            assert (qos, retain) == (contract.LOG_CHUNK_ACK_QOS, contract.LOG_CHUNK_ACK_RETAIN)
            contract.LogChunkAck.model_validate(payload)
            result.append((payload["session_id"], payload["seq"]))
    return result


# --- The sample log -----------------------------------------------------------------------------------------

SCENARIOS_WITH_OUTINGS = [name for name in ("afternoon", "partial", "one_run", "go_to_place")]


@pytest.mark.parametrize("name", SCENARIOS_WITH_OUTINGS)
@pytest.mark.parametrize("weather_fails", [False, True])
async def test_sample_log_gives_the_expected_outing(
    db, iot, fake_evaluation, open_meteo, name, weather_fails
):
    open_meteo.fail = weather_fails
    _, device = await linked(db)
    await send_all(db, iot, device, load_log_chunks(name))
    [outing] = await outings_of(db)
    [want] = EXPECTED[name]["outings"]
    assert outing.status == OutingStatus.EVALUATED
    [measurement] = fake_evaluation.measurements()
    assert_matches(outing, measurement, want)
    assert measurement.weather_used is not weather_fails
    quest = await db.get(Quest, outing.quest_id)
    assert quest is not None and quest.status == QuestStatus.OPEN  # the open quest at the start
    assert len(measurement.timeline) == round(
        (stamp(want["ended_at"]) - stamp(want["started_at"])).seconds / 60
    )


async def test_quest_is_the_one_open_when_the_outing_is_made_even_if_it_is_newer(db, iot, fake_evaluation):
    """Leader decision: no comparison with quests.created_at (the simulator sends a log from the past)."""
    player, device = await linked(db)
    old = await db.scalar(select(Quest).where(Quest.player_id == player.id))
    old.status = QuestStatus.COMPLETED
    newer = Quest(
        player_id=player.id,
        source=old.source,
        quest_type=old.quest_type,
        params=old.params,
        instruction=old.instruction,
        energy_reward=old.energy_reward,
        status=QuestStatus.OPEN,
        created_at=datetime(2026, 11, 7, 17, 0, tzinfo=UTC),  # long after the outing (16:02)
    )
    db.add(newer)
    await db.commit()
    await send_all(db, iot, device, load_log_chunks("one_run"))
    [outing] = await outings_of(db)
    assert utc(outing.started_at) < datetime(2026, 11, 7, 17, 0, tzinfo=UTC)
    assert outing.quest_id == newer.id


async def test_no_linked_player_gives_an_outing_without_quest(db, iot, fake_evaluation):
    from tests.factories import make_device

    await make_play_area(db)
    device = await make_device(db)
    await send_all(db, iot, device, load_log_chunks("one_run"))
    [outing] = await outings_of(db)
    assert outing.quest_id is None


async def test_afternoon_timeline(db, iot, fake_evaluation):
    _, device = await linked(db)
    await send_all(db, iot, device, load_log_chunks("afternoon"))
    [measurement] = fake_evaluation.measurements()
    timeline = measurement.timeline
    assert [m.minute for m in timeline] == list(range(12))
    assert timeline[0].outdoor_score == 0.65  # the doorstep
    assert all(m.outdoor_score == 1.0 for m in timeline[1:])
    assert sum(m.activity.r for m in timeline) == 21 + 22 + 22  # the first run has 1 s of w inside
    assert all(m.activity.s + m.activity.w + m.activity.r <= 60 for m in timeline)


async def test_no_time_is_stored_and_acknowledged_without_outings(db, iot, fake_evaluation):
    _, device = await linked(db)
    chunks = load_log_chunks("no_time")
    await send_all(db, iot, device, chunks)
    assert await outings_of(db) == []
    assert fake_evaluation.calls == []
    assert acks(iot) == [("0f1e2d3c", c["seq"]) for c in chunks]
    log_session = await db.scalar(select(LogSession))
    assert (log_session.boot_epoch, log_session.started_at, log_session.last_line_at) == (None, None, None)
    assert await db.scalar(select(func.count(LogChunk.id))) == len(chunks)


@pytest.mark.parametrize("seed", [1, 2, 3])
async def test_chunks_in_any_order_give_the_same_outing(db, iot, fake_evaluation, seed):
    _, device = await linked(db)
    chunks = load_log_chunks("partial")
    random.Random(seed).shuffle(chunks)
    await send_all(db, iot, device, chunks)
    [outing] = await outings_of(db)
    [measurement] = fake_evaluation.measurements()
    assert_matches(outing, measurement, EXPECTED["partial"]["outings"][0])


async def test_window_of_four_with_a_late_resend(db, iot, fake_evaluation):
    """The communicator sends 4 ahead; one chunk is lost and comes again after 30 s."""
    _, device = await linked(db)
    chunks = load_log_chunks("afternoon")
    lost = chunks.pop(12)  # an outdoor minute
    await send_all(db, iot, device, chunks[:15])
    [outing] = await outings_of(db)
    assert outing.status == OutingStatus.RECEIVING
    await send(db, iot, device, lost)
    await send_all(db, iot, device, chunks[15:])
    [outing] = await outings_of(db)
    [measurement] = fake_evaluation.measurements()
    assert_matches(outing, measurement, EXPECTED["afternoon"]["outings"][0])


async def test_duplicates_are_stored_once_and_acknowledged_every_time(db, iot, fake_evaluation):
    _, device = await linked(db)
    chunks = load_log_chunks("one_run")
    doubled = [chunk for chunk in chunks for _ in range(2)]
    await send_all(db, iot, device, doubled)
    assert await db.scalar(select(func.count(LogChunk.id))) == len(chunks)
    assert acks(iot) == [("5e6f7a8b", c["seq"]) for c in doubled]
    [outing] = await outings_of(db)
    assert len(fake_evaluation.calls) == 1
    assert_matches(outing, fake_evaluation.measurements()[0], EXPECTED["one_run"]["outings"][0])


async def test_the_outing_receives_while_chunks_come_in(db, iot, fake_evaluation):
    _, device = await linked(db)
    chunks = load_log_chunks("afternoon")
    await send_all(db, iot, device, chunks[:11])
    assert await outings_of(db) == []  # one outdoor minute is no outing yet
    await send(db, iot, device, chunks[11])
    [outing] = await outings_of(db)
    assert (outing.status, outing.ended_at) == (OutingStatus.RECEIVING, None)
    assert utc(outing.started_at) == stamp("2026-11-07T14:10:00Z")
    # 4 indoor minutes after the last outdoor one: still receiving; the 5th closes it
    await send_all(db, iot, device, chunks[12:26])
    assert (await db.get(Outing, outing.id)).status == OutingStatus.RECEIVING
    await send(db, iot, device, chunks[26])
    await db.refresh(outing)
    assert outing.status == OutingStatus.EVALUATED
    assert fake_evaluation.calls[0][2] is True  # first_time


async def test_a_new_outdoor_minute_after_three_indoor_minutes_starts_a_new_outing(db, iot, fake_evaluation):
    from tests.fixtures.log_chunks.make_fixtures import Session

    _, device = await linked(db)
    session = Session("0a0b0c0d", datetime(2026, 11, 7, 9, 0, tzinfo=UTC))
    session.minutes("indoor", 1).minutes("outdoor", 3).minutes("indoor", 3).minutes("outdoor", 2)
    session.minutes("indoor", 1)
    await send_all(db, iot, device, session.chunks())
    first, second = await outings_of(db)
    assert first.status == OutingStatus.EVALUATED
    assert (utc(first.started_at), utc(first.ended_at)) == (
        datetime(2026, 11, 7, 9, 1, tzinfo=UTC),
        datetime(2026, 11, 7, 9, 4, tzinfo=UTC),
    )
    assert second.status == OutingStatus.RECEIVING
    assert utc(second.started_at) == datetime(2026, 11, 7, 9, 7, tzinfo=UTC)


async def test_a_single_outdoor_minute_is_no_outing(db, iot, fake_evaluation):
    from tests.fixtures.log_chunks.make_fixtures import Session

    _, device = await linked(db)
    session = Session("0a0b0c0d", datetime(2026, 11, 7, 9, 0, tzinfo=UTC))
    session.minutes("indoor", 2).minutes("outdoor", 1).minutes("indoor", 6)
    await send_all(db, iot, device, session.chunks())
    assert await outings_of(db) == []
    assert await close_idle_outings(
        db, iot, RECEIVED_AT + timedelta(minutes=RECEIVING_IDLE_MINUTES, seconds=30)
    )
    assert await outings_of(db) == []


async def test_a_session_change_closes_the_outing_of_the_older_session(db, iot, fake_evaluation):
    _, device = await linked(db)
    chunks = load_log_chunks("afternoon")
    await send_all(db, iot, device, chunks[:15])
    [outing] = await outings_of(db)
    assert outing.status == OutingStatus.RECEIVING
    newer = load_log_chunks("partial")[0]
    await send(db, iot, device, newer)
    await db.refresh(outing)
    assert outing.status == OutingStatus.EVALUATED
    assert utc(outing.ended_at) == datetime(2026, 11, 7, 14, 15, tzinfo=UTC)  # the last outdoor minute so far


async def test_an_older_session_sent_later_does_not_close_the_newer_one(db, iot, fake_evaluation):
    _, device = await linked(db)
    await send_all(db, iot, device, load_log_chunks("partial")[:6])
    [outing] = await outings_of(db)
    await send(db, iot, device, load_log_chunks("afternoon")[0])  # boot_epoch is earlier
    await db.refresh(outing)
    assert outing.status == OutingStatus.RECEIVING


async def test_idle_closes_a_receiving_outing(db, iot, fake_evaluation):
    _, device = await linked(db)
    chunks = load_log_chunks("afternoon")
    await send_all(db, iot, device, chunks[:20])
    [outing] = await outings_of(db)
    last = RECEIVED_AT + timedelta(seconds=19)
    assert await close_idle_outings(db, iot, last + timedelta(minutes=RECEIVING_IDLE_MINUTES - 1)) == 0
    assert (await db.get(Outing, outing.id)).status == OutingStatus.RECEIVING
    assert await close_idle_outings(db, iot, last + timedelta(minutes=RECEIVING_IDLE_MINUTES, seconds=1)) == 1
    await db.refresh(outing)
    assert outing.status == OutingStatus.EVALUATED
    assert utc(outing.ended_at) == datetime(2026, 11, 7, 14, 20, tzinfo=UTC)
    # Once closed, a later round does nothing more
    later = last + timedelta(minutes=RECEIVING_IDLE_MINUTES + 30)
    assert await close_idle_outings(db, iot, later) == 0
    assert len(fake_evaluation.calls) == 1


async def test_idle_uses_chunks_behind_a_hole(db, iot, fake_evaluation):
    """A chunk never arrives: while receiving nothing after the hole counts, the idle close uses it all."""
    _, device = await linked(db)
    chunks = load_log_chunks("one_run")
    del chunks[1]  # an indoor minute before the outing
    await send_all(db, iot, device, chunks)
    assert await outings_of(db) == []
    await close_idle_outings(db, iot, RECEIVED_AT + timedelta(minutes=RECEIVING_IDLE_MINUTES, seconds=30))
    [outing] = await outings_of(db)
    assert outing.status == OutingStatus.EVALUATED
    assert_matches(outing, fake_evaluation.measurements()[0], EXPECTED["one_run"]["outings"][0])


async def test_a_failing_evaluation_leaves_the_outing_closed(db, iot, fake_evaluation):
    fake_evaluation.fail = True
    _, device = await linked(db)
    await send_all(db, iot, device, load_log_chunks("one_run"))
    [outing] = await outings_of(db)
    assert outing.status == OutingStatus.CLOSED
    assert await db.scalar(select(func.count(OutingResult.id))) == 0


async def test_clock_time_that_comes_later_fills_in_the_session(db, iot, fake_evaluation):
    _, device = await linked(db)
    chunks = load_log_chunks("afternoon")
    for chunk in chunks[:5]:
        chunk["boot_epoch"] = None
    await send_all(db, iot, device, chunks)
    log_session = await db.scalar(select(LogSession))
    assert log_session.boot_epoch == EXPECTED["afternoon"]["boot_epoch"]
    assert utc(log_session.started_at) == datetime(2026, 11, 7, 14, 0, tzinfo=UTC)
    assert utc(log_session.last_line_at) == datetime(2026, 11, 7, 14, 27, 39, tzinfo=UTC)
    [outing] = await outings_of(db)
    assert_matches(outing, fake_evaluation.measurements()[0], EXPECTED["afternoon"]["outings"][0])


async def test_live_events_and_console_signals(db, iot, fake_evaluation):
    player, device = await linked(db)
    chunks = load_log_chunks("one_run")
    events: list[dict[str, Any]] = []
    async with iot.hub.subscribe() as queue, console_listener(player.id) as console:
        await send_all(db, iot, device, chunks[:4])
        assert console.get_nowait() == {"type": "console"}  # an outing started receiving
        await send_all(db, iot, device, chunks[4:])
        assert console.get_nowait() == {"type": "console"}  # closed
        while not queue.empty():
            events.append(queue.get_nowait())
    outing_events = [e for e in events if e["type"] == "outing"]
    assert outing_events[0]["status"] == OutingStatus.RECEIVING
    assert {e["outing_id"] for e in outing_events} == {(await outings_of(db))[0].id}
    assert [e["status"] for e in outing_events][-2:] == [OutingStatus.CLOSED, OutingStatus.EVALUATED]
    assert outing_events[-1]["chunks_received"] == 4  # 4 outdoor minutes
    counts = [e["chunks_received"] for e in outing_events if e["status"] == OutingStatus.RECEIVING]
    assert counts == sorted(counts)
    assert all(
        set(e) == {"type", "device_id", "outing_id", "status", "chunks_received"} for e in outing_events
    )
    chunk_events = [e for e in events if e["type"] == contract.KIND_LOG_CHUNK]
    assert [e["seq"] for e in chunk_events] == [c["seq"] for c in chunks]


# --- Store, ack, prune and sync state ---------------------------------------------------------------------


async def test_store_chunk_keeps_the_raw_payload(db, iot):
    _, device = await linked(db)
    raw = load_log_chunks("afternoon")[0]
    raw["signals"][0]["wifi_rssi"] = None
    del raw["signals"][1]["wifi_rssi"]
    stored = await store_chunk(db, device, contract.LogChunk.model_validate(raw), raw, RECEIVED_AT)
    assert (stored.duplicate, stored.new_session) == (False, True)
    chunk = await db.scalar(select(LogChunk))
    assert chunk.payload == raw
    assert "wifi_rssi" in chunk.payload["signals"][0] and "wifi_rssi" not in chunk.payload["signals"][1]
    again = await store_chunk(db, device, contract.LogChunk.model_validate(raw), raw, RECEIVED_AT)
    assert (again.duplicate, again.new_session) == (True, False)


async def test_same_session_id_on_two_devices_are_two_sessions(db, iot, fake_evaluation):
    from tests.factories import make_device

    _, device = await linked(db)
    other = await make_device(db, "comm-2")
    raw = load_log_chunks("afternoon")[0]
    await send(db, iot, device, raw)
    await send(db, iot, other, raw)
    assert await db.scalar(select(func.count(LogSession.id))) == 2
    assert await db.scalar(select(func.count(LogChunk.id))) == 2


async def test_ack_without_broker_is_a_warning_and_the_chunk_is_stored(db, iot, caplog):
    _, device = await linked(db)
    iot.broker.connected = False
    await send(db, iot, device, load_log_chunks("afternoon")[0])
    assert await db.scalar(select(func.count(LogChunk.id))) == 1
    assert "niet verstuurd" in caplog.text


async def test_publish_chunk_ack_message(iot):
    assert await publish_chunk_ack(iot.broker, "comm-1", "3f9a1c2e", 12)
    assert iot.broker.published == [
        (
            "devices/comm-1/log_chunk_ack",
            {"v": contract.VERSION, "session_id": "3f9a1c2e", "seq": 12},
            1,
            False,
        )
    ]


async def test_prune_log_chunks_keeps_sessions_and_outings(db, iot, fake_evaluation):
    _, device = await linked(db)
    chunks = load_log_chunks("one_run")
    await send_all(db, iot, device, chunks[:6], start=RECEIVED_AT - timedelta(days=31))
    await send_all(db, iot, device, chunks[6:], start=RECEIVED_AT)
    assert await prune_log_chunks(db, 30, now=RECEIVED_AT) == 6
    assert await db.scalar(select(func.count(LogChunk.id))) == len(chunks) - 6
    assert await db.scalar(select(func.count(LogSession.id))) == 1
    assert len(await outings_of(db)) == 1


async def test_sync_state(db, iot, fake_evaluation):
    _, device = await linked(db)
    assert await sync_state(db, device.id) == type(await sync_state(db, device.id))(
        receiving=False, chunks_received=0, last_chunk_at=None
    )
    chunks = load_log_chunks("afternoon")
    await send_all(db, iot, device, chunks[:16])
    state = await sync_state(db, device.id)
    assert state.receiving is True
    assert state.chunks_received == 6  # 14:10 .. 14:15
    assert state.last_chunk_at == RECEIVED_AT + timedelta(seconds=15)
    await send_all(db, iot, device, chunks[16:])
    assert (await sync_state(db, device.id)).receiving is False


@pytest.mark.parametrize("fail", [False, True])
async def test_open_meteo_is_asked_once_per_day_not_per_chunk(db, iot, fake_evaluation, open_meteo, fail):
    open_meteo.fail = fail
    _, device = await linked(db)
    await send_all(db, iot, device, load_log_chunks("afternoon"))
    assert len(open_meteo.requests) == 1


async def test_without_play_area_there_is_no_weather(db, iot, fake_evaluation, open_meteo):
    _, device = await make_linked_player(db)
    await send_all(db, iot, device, load_log_chunks("one_run"))
    assert open_meteo.requests == []
    assert fake_evaluation.measurements()[0].weather_used is False


async def test_handled_chunks_fill_the_minute_values(db, iot, fake_evaluation):
    """sensor_minutes (sprint 6b): every second of the log lands in a minute, a duplicate adds nothing."""
    from app.models.sensor_minute import SensorMinute

    _, device = await linked(db)
    chunks = load_log_chunks("one_run")
    await send_all(db, iot, device, chunks)
    await send(db, iot, device, chunks[0])
    rows = (await db.scalars(select(SensorMinute))).all()
    assert sum(sum(row.activity.values()) for row in rows) == sum(
        raw["activity"].count("s") + raw["activity"].count("w") + raw["activity"].count("r") for raw in chunks
    )
    assert sum(row.steps for row in rows) == sum(sum(raw["steps"]) for raw in chunks)
