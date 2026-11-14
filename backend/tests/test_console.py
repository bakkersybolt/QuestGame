"""The console (#2): GET /console with its display rules, marking messages read and the live signal."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.v1.endpoints.console import _forward_device_events
from app.core.security import SESSION_COOKIE
from app.db.session import get_db
from app.iot import contract
from app.iot.service import get_iot
from app.main import app
from app.models.device import Telemetry
from app.models.guardian import Guardian, GuardianElement, GuardianStatus
from app.models.log import LogChunk, LogSession
from app.models.message import Message
from app.models.meter import Meter, MeterKey, MeterState
from app.models.outing import OutingStatus
from app.models.player import Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.services.console import build_console_read
from app.services.console_events import console_listener, listener_count, notify_console
from app.services.outings import chunks_received
from app.services.quest_catalog import ONBOARDING_SERIES
from tests.conftest import player_cookie
from tests.factories import (
    ENERGY_LOW_TEXT,
    LINKED_AT,
    make_device,
    make_linked_player,
    make_log_session,
    make_outing,
    make_player,
)

API = "/api/v1/console"
NOW = datetime(2026, 11, 7, 16, 0, tzinfo=UTC)


async def linked(db, player_client=None):
    """The linked state (communicator comm-1, online, last seen at LINKED_AT) for the player of
    `player_client`, or for a new player."""
    player = await db.get(Player, player_client.player_id) if player_client else None
    return await make_linked_player(db, player=player)


def add_telemetry(db, device, received_at: datetime, **data) -> None:
    db.add(Telemetry(device_pk=device.id, received_at=received_at, uptime_ms=1000, data=data))


def meters(read) -> dict[str, tuple[str, int | str | None]]:
    return {m.key.value: (m.state.value, m.value) for m in read.meters}


# --- GET /console -----------------------------------------------------------------------------------------


async def test_console_right_after_linking(player_client, db):
    await linked(db, player_client)
    body = (await player_client.get(API)).json()

    assert body["rank"] == "Nieuwe wachter"
    assert body["player"]["comm_energy"] == 5
    assert body["player"]["buddy_element"] == "wind"
    assert body["guardians"] == [
        {"element": element, "status": "offline", "name": None}
        for element in ("fire", "wind", "ice", "water")
    ]
    assert [m["key"] for m in body["meters"]] == [key.value for key in MeterKey]
    assert body["quest"]["quest_type"] == "run_intervals"
    assert body["quest"]["params"] == {"runs": 3, "seconds": 20}
    assert body["quest"]["status"] == "open"
    assert [m["text"] for m in body["messages"]] == [ENERGY_LOW_TEXT]
    assert body["messages"][0]["read_at"] is None
    assert body["device"]["device_id"] == "comm-1"
    assert body["device"]["online"] is True
    assert body["device"]["mode"] == "low_energy"
    assert body["device"]["last_seen_at"].startswith(LINKED_AT.strftime("%Y-%m-%dT%H:%M:%S"))


async def test_revealed_guardian_shows_its_name(db):
    player, _ = await linked(db)
    wind = await db.scalar(select(Guardian).where(Guardian.element == GuardianElement.WIND))
    wind.revealed_at = NOW
    wind.status = GuardianStatus.ONLINE
    await db.commit()

    read = await build_console_read(db, player.id, now=NOW)
    names = {g.element.value: (g.status.value, g.name) for g in read.guardians}
    assert names == {
        "fire": ("offline", None),
        "wind": ("online", "Wian"),
        "ice": ("offline", None),
        "water": ("offline", None),
    }


async def test_meter_values_at_the_start(db):
    player, device = await linked(db)
    add_telemetry(db, device, NOW - timedelta(minutes=1), battery_pct=87.4, heap=1)
    await db.commit()

    values = meters(await build_console_read(db, player.id, now=NOW))
    assert values["battery"] == ("working", 87)
    assert values["movement"] == ("working", "active")
    assert values["connection"] == ("working", "weak")
    for key in ("temperature", "compass", "location", "light", "microphone", "camera"):
        assert values[key] == ("needs_repair", None)


async def test_battery_comes_from_the_last_telemetry_with_battery_pct(db):
    player, device = await linked(db)
    add_telemetry(db, device, NOW - timedelta(minutes=30), battery_pct=90)
    add_telemetry(db, device, NOW - timedelta(minutes=20), battery_pct=64)
    add_telemetry(db, device, NOW - timedelta(minutes=10), heap=1)
    await db.commit()

    values = meters(await build_console_read(db, player.id, now=NOW))
    assert values["battery"] == ("working", 64)
    # The last telemetry is 10 minutes old: no movement
    assert values["movement"] == ("working", "idle")


async def test_without_telemetry_battery_is_unknown_and_movement_idle(db):
    player, _ = await linked(db)
    values = meters(await build_console_read(db, player.id, now=NOW))
    assert values["battery"] == ("working", None)
    assert values["movement"] == ("working", "idle")


async def test_connection_is_good_from_50_and_none_when_offline(db):
    player, device = await linked(db)
    player.comm_energy = 50
    await db.commit()
    assert meters(await build_console_read(db, player.id, now=NOW))["connection"] == ("working", "good")

    device.online = False
    await db.commit()
    assert meters(await build_console_read(db, player.id, now=NOW))["connection"] == ("working", "none")


async def test_a_meter_that_needs_repair_has_no_value(db):
    player, device = await linked(db)
    battery = await db.scalar(select(Meter).where(Meter.key == MeterKey.BATTERY))
    battery.state = MeterState.NEEDS_REPAIR
    add_telemetry(db, device, NOW, battery_pct=80)
    await db.commit()
    assert meters(await build_console_read(db, player.id, now=NOW))["battery"] == ("needs_repair", None)


async def test_last_20_messages_newest_first(db):
    player, _ = await linked(db)
    # After the onboarding message, which linking writes at the real time
    start = datetime.now(UTC) + timedelta(days=1)
    db.add_all(
        Message(player_id=player.id, text=f"bericht {i}", created_at=start + timedelta(minutes=i))
        for i in range(25)
    )
    await db.commit()

    read = await build_console_read(db, player.id, now=NOW)
    assert [m.text for m in read.messages] == [f"bericht {i}" for i in range(24, 4, -1)]


async def test_only_the_open_quest(db):
    player, _ = await linked(db)
    quest = await db.scalar(select(Quest))
    quest.status = QuestStatus.COMPLETED
    await db.commit()
    assert (await build_console_read(db, player.id, now=NOW)).quest is None


async def test_other_players_data_stays_out(db):
    player, _ = await linked(db)
    other = await make_player(db, name="Ander")
    await make_linked_player(db, player=other, device=await make_device(db, "comm-2", login_code="1111"))

    read = await build_console_read(db, player.id, now=NOW)
    assert read.device.device_id == "comm-1"
    assert len(read.messages) == 1
    assert len(read.guardians) == 4


async def test_without_link_409_for_player_and_admin(player_client, client, db):
    assert (await player_client.get(API)).status_code == 409
    assert (await client.get(API)).status_code == 409


async def test_admin_sees_the_one_player(player_client, client, db):
    await linked(db, player_client)
    body = (await client.get(API)).json()
    assert body["player"]["id"] == player_client.player_id


# --- sync, series and fully_charged (sprint 6) --------------------------------------------------------------

# The afternoon session: boot at 13:59:56 UTC, chunk i starts at uptime 4 s + i minutes (14:00 + i)
AFTERNOON = datetime(2026, 11, 7, 14, 0, tzinfo=UTC)


async def add_chunks(db, session: LogSession, seqs: range, received_at: datetime) -> None:
    db.add_all(
        LogChunk(
            log_session_id=session.id,
            seq=seq,
            start_ms=4000 + seq * 60_000,
            payload={"activity": "s" * 60},
            received_at=received_at,
        )
        for seq in seqs
    )
    await db.commit()


async def test_sync_without_any_log(db):
    player, _ = await linked(db)
    sync = (await build_console_read(db, player.id, now=NOW)).sync
    assert sync.model_dump() == {"receiving": False, "chunks_pending": 0, "last_chunk_at": None}


async def test_sync_while_an_outing_is_receiving(db):
    player, device = await linked(db)
    session = await make_log_session(db, device)
    # 14 chunks (14:00-14:13); the outing starts at 14:10, so chunks 10-13 belong to it
    await add_chunks(db, session, range(14), received_at=NOW - timedelta(minutes=20))
    await make_outing(db, device, log_session=session, status=OutingStatus.RECEIVING)

    sync = (await build_console_read(db, player.id, now=NOW)).sync
    assert sync.receiving is True
    assert sync.chunks_pending == 4
    assert sync.last_chunk_at == NOW - timedelta(minutes=20)


async def test_sync_counts_the_same_chunks_as_the_outing_page(db):
    """#2 ("Log komt binnen") and #7 ("Stukken komen binnen (N ontvangen)") show the same number."""
    player, device = await linked(db)
    session = await make_log_session(db, device)
    # a short last chunk (30 s) and one chunk of indoor minutes before the outing
    await add_chunks(db, session, range(9, 14), received_at=NOW - timedelta(minutes=1))
    db.add(
        LogChunk(
            log_session_id=session.id,
            seq=14,
            start_ms=4000 + 14 * 60_000,
            payload={"activity": "s" * 30},
            received_at=NOW,
        )
    )
    await db.commit()
    outing = await make_outing(db, device, log_session=session, status=OutingStatus.RECEIVING)

    sync = (await build_console_read(db, player.id, now=NOW)).sync
    assert sync.chunks_pending == await chunks_received(db, outing)
    assert sync.chunks_pending == 5


async def test_sync_ignores_chunks_without_a_receiving_outing(db):
    """The communicator logs continuously: at home a chunk comes in every minute; no "Log komt binnen"."""
    player, device = await linked(db)
    session = await make_log_session(db, device)
    await add_chunks(db, session, range(5, 8), received_at=NOW - timedelta(seconds=10))

    sync = (await build_console_read(db, player.id, now=NOW)).sync
    assert sync.model_dump() == {
        "receiving": False,
        "chunks_pending": 0,
        "last_chunk_at": NOW - timedelta(seconds=10),
    }


async def test_sync_after_the_log_is_in(db):
    player, device = await linked(db)
    session = await make_log_session(db, device)
    await add_chunks(db, session, range(28), received_at=NOW - timedelta(minutes=10))
    await make_outing(db, device, log_session=session, status=OutingStatus.EVALUATED)

    sync = (await build_console_read(db, player.id, now=NOW)).sync
    assert sync.model_dump() == {
        "receiving": False,
        "chunks_pending": 0,
        "last_chunk_at": NOW - timedelta(minutes=10),
    }


async def test_sync_ignores_other_devices(db):
    player, _ = await linked(db)
    other = await make_device(db, "comm-2")
    session = await make_log_session(db, other)
    await add_chunks(db, session, range(3), received_at=NOW)
    await make_outing(db, other, log_session=session, status=OutingStatus.RECEIVING)

    sync = (await build_console_read(db, player.id, now=NOW)).sync
    assert sync.model_dump() == {"receiving": False, "chunks_pending": 0, "last_chunk_at": None}


async def give(db, player, step: int, **fields) -> Quest:
    """Completes the open quest and opens step `step` (1-based) of the series."""
    current = await db.scalar(select(Quest).where(Quest.status == QuestStatus.OPEN))
    current.status = QuestStatus.COMPLETED
    series = ONBOARDING_SERIES[step - 1]
    quest = Quest(
        player_id=player.id,
        source=QuestSource.ONBOARDING,
        quest_type=series.quest_type,
        params=dict(series.params),
        instruction=series.instruction,
        energy_reward=series.energy_reward,
        status=QuestStatus.OPEN,
        **fields,
    )
    db.add(quest)
    await db.commit()
    return quest


async def test_series_is_null_for_the_first_quest(db):
    player, _ = await linked(db)
    assert (await build_console_read(db, player.id, now=NOW)).series is None


@pytest.mark.parametrize("step", [1, 2, 3])
async def test_series_step_of_the_open_quest(db, step):
    player, _ = await linked(db)
    await give(db, player, step)
    series = (await build_console_read(db, player.id, now=NOW)).series
    assert series.model_dump() == {"step": step, "total": 3}


async def test_series_step_of_a_follow_up(db):
    player, _ = await linked(db)
    step_1 = await give(db, player, 1)
    step_1.status = QuestStatus.PARTIAL
    db.add(
        Quest(
            player_id=player.id,
            source=QuestSource.FOLLOW_UP,
            parent_quest_id=step_1.id,
            quest_type="be_outside",
            params={"minutes": 5},
            instruction="Nog 5 minuten buiten!",
            energy_reward=12,
            status=QuestStatus.OPEN,
        )
    )
    await db.commit()
    read = await build_console_read(db, player.id, now=NOW)
    assert read.series.model_dump() == {"step": 1, "total": 3}
    assert read.quest.parent_quest_id == step_1.id


async def test_fully_charged_at_100_without_a_quest(db):
    player, _ = await linked(db)
    quest = await db.scalar(select(Quest))
    quest.status = QuestStatus.COMPLETED
    player.comm_energy = 100
    await db.commit()
    read = await build_console_read(db, player.id, now=NOW)
    assert read.fully_charged is True
    assert read.series is None


async def test_not_fully_charged_below_100_or_with_a_quest(db):
    player, _ = await linked(db)
    player.comm_energy = 100
    await db.commit()
    assert (await build_console_read(db, player.id, now=NOW)).fully_charged is False
    quest = await db.scalar(select(Quest))
    quest.status = QuestStatus.COMPLETED
    player.comm_energy = 99
    await db.commit()
    assert (await build_console_read(db, player.id, now=NOW)).fully_charged is False


# --- POST /messages/{id}/read ----------------------------------------------------------------------------


async def test_reading_an_own_message_sets_read_at_once(player_client, db):
    await linked(db, player_client)
    message = await db.scalar(select(Message))

    assert (await player_client.post(f"/api/v1/messages/{message.id}/read")).status_code == 204
    await db.refresh(message)
    first = message.read_at
    assert first is not None

    assert (await player_client.post(f"/api/v1/messages/{message.id}/read")).status_code == 204
    await db.refresh(message)
    assert message.read_at == first

    body = (await player_client.get(API)).json()
    assert body["messages"][0]["read_at"] is not None


async def test_reading_a_message_of_another_player_is_404(player_client, db):
    other = await make_player(db, name="Ander")
    await make_linked_player(db, player=other, device=await make_device(db, "comm-2", login_code="1111"))
    message = await db.scalar(select(Message).where(Message.player_id == other.id))

    response = await player_client.post(f"/api/v1/messages/{message.id}/read")
    assert response.status_code == 404
    assert response.json()["detail"] == "Bericht niet gevonden"
    await db.refresh(message)
    assert message.read_at is None


async def test_reading_a_message_signals_the_console(player_client, db):
    await linked(db, player_client)
    message = await db.scalar(select(Message))
    async with console_listener(player_client.player_id) as signals:
        await player_client.post(f"/api/v1/messages/{message.id}/read")
        assert signals.get_nowait() == {"type": "console"}


# --- Live signals ----------------------------------------------------------------------------------------


async def test_notify_console_reaches_only_that_player():
    async with console_listener(1) as mine, console_listener(2) as other:
        await notify_console(1)
        await notify_console(1)  # one pending signal is enough
        assert mine.qsize() == 1
        assert other.empty()
    assert listener_count(1) == 0


async def test_notify_console_without_listeners_does_nothing():
    await notify_console(12345)


async def run_forwarder(db, player_id: int, events: list[dict]) -> "asyncio.Queue[dict[str, str]]":
    queue: asyncio.Queue[dict] = asyncio.Queue()
    for event in events:
        queue.put_nowait(event)
    signals: asyncio.Queue[dict[str, str]] = asyncio.Queue(1)
    task = asyncio.create_task(_forward_device_events(db, player_id, queue, signals))
    for _ in range(100):
        if queue.empty():
            break
        await asyncio.sleep(0.01)
    await asyncio.sleep(0.05)
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    return signals


def device_event(kind: str, device_id: str = "comm-1") -> dict:
    return {"type": kind, "device_id": device_id, "at": NOW.isoformat()}


@pytest.mark.parametrize("kind", [contract.KIND_STATUS, contract.KIND_TELEMETRY])
async def test_status_and_telemetry_of_the_linked_device_signal(db, kind):
    player, _ = await linked(db)
    signals = await run_forwarder(db, player.id, [device_event(kind)])
    assert signals.get_nowait() == {"type": "console"}


async def test_other_devices_and_other_events_do_not_signal(db):
    player, _ = await linked(db)
    await make_device(db, "comm-2")
    events = [
        device_event(contract.KIND_STATUS, "comm-2"),
        device_event(contract.KIND_STATUS, "unknown"),
        device_event(contract.KIND_LIVE),
        device_event(contract.KIND_LOG),
        {"type": "raw", "topic": "x"},
    ]
    signals = await run_forwarder(db, player.id, events)
    assert signals.empty()


@pytest.fixture
def stream_client(session_maker, iot):
    async def override_db():
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_iot] = lambda: iot
    # Without `with`: the lifespan (database, broker) does not run
    yield lambda player_id: TestClient(app, cookies={SESSION_COOKIE: player_cookie(player_id)})
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_iot, None)


async def test_stream_passes_on_notify_console(stream_client, db):
    player = await make_player(db)
    with stream_client(player.id).websocket_connect(f"{API}/stream") as ws:
        assert ws.receive_json() == {"type": "console"}  # right after connecting
        ws.portal.call(notify_console, player.id)
        assert ws.receive_json() == {"type": "console"}
    assert listener_count(player.id) == 0


async def test_stream_signals_when_the_linked_device_goes_offline(stream_client, db, iot):
    player, _ = await linked(db)
    with stream_client(player.id).websocket_connect(f"{API}/stream") as ws:
        assert ws.receive_json() == {"type": "console"}
        ws.portal.call(iot.hub.publish, device_event(contract.KIND_STATUS) | {"state": "offline"})
        assert ws.receive_json() == {"type": "console"}
