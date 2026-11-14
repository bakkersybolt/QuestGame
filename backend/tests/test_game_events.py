"""Game events (sprint 6b, plak 32): every change of energy, quest, message, reveal and mode writes one in the
same transaction, and they go out live as `{"type": "game_event", ...}` after the commit."""

import asyncio
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.models.device import DeviceMode
from app.models.game_event import GameEvent, GameEventKind
from app.models.quest import Quest, QuestStatus
from app.services import compass, onboarding
from app.services.evaluation import evaluate_outing
from app.services.game_events import (
    GAME_EVENT_TYPE,
    publish_pending_game_events,
    record_game_event,
)
from tests.factories import (
    make_afternoon_with_outing,
    make_device,
    make_linked_player,
    make_outing,
    make_place,
    make_play_area,
    make_player,
)
from tests.test_evaluation import measurement_of, open_quest

K = GameEventKind
NOW = datetime(2026, 11, 14, 12, 0, tzinfo=UTC)


async def kinds(db, player_id: int) -> list[str]:
    rows = await db.scalars(select(GameEvent).where(GameEvent.player_id == player_id).order_by(GameEvent.id))
    return [row.kind for row in rows]


async def events(db, player_id: int) -> list[GameEvent]:
    return list(
        (
            await db.scalars(select(GameEvent).where(GameEvent.player_id == player_id).order_by(GameEvent.id))
        ).all()
    )


def drain(queue: "asyncio.Queue[dict]") -> list[dict]:
    found = []
    while not queue.empty():
        found.append(queue.get_nowait())
    return found


async def test_linking_writes_start_energy_quest_message_and_mode(db, iot):
    player = await make_player(db)
    device = await make_device(db)
    async with iot.hub.subscribe() as queue:
        await onboarding.link_device(db, device, player, now=NOW)
        assert await publish_pending_game_events(db, iot.hub) == 4
        live = drain(queue)
    rows = await events(db, player.id)
    assert [row.kind for row in rows] == [
        K.ENERGY_CHANGED,
        K.QUEST_OPENED,
        K.MESSAGE_RECEIVED,
        K.MODE_CHANGED,
    ]
    assert (rows[0].energy_after, rows[0].detail) == (5, {"reason": "start"})
    assert rows[1].quest_id is not None and rows[2].message_id is not None
    assert rows[3].detail == {"mode": "low_energy", "device_id": "comm-1"}
    assert all(row.occurred_at.replace(tzinfo=UTC) == NOW for row in rows)
    assert [event["type"] for event in live] == [GAME_EVENT_TYPE] * 4
    assert live[0]["kind"] == "energy_changed" and live[0]["energy_after"] == 5
    # Nothing is published twice
    assert await publish_pending_game_events(db, iot.hub) == 0


async def test_a_second_device_of_an_onboarded_player_only_changes_its_mode(db, iot):
    player, _ = await make_linked_player(db)
    second = await make_device(db, "comm-2")
    await onboarding.link_device(db, second, player, now=NOW)
    assert await kinds(db, player.id) == [K.MODE_CHANGED]


async def test_evaluation_writes_energy_quest_contact_and_next_step(db, iot):
    player, device = await make_linked_player(db)
    quest = await open_quest(db, player)
    outing = await make_outing(db, device, quest=quest, status="closed", result=None)
    async with iot.hub.subscribe() as queue:
        await evaluate_outing(db, iot, outing, measurement_of("afternoon"), first_time=True)
        live = [event for event in drain(queue) if event["type"] == GAME_EVENT_TYPE]
    rows = await events(db, player.id)
    assert [row.kind for row in rows] == [
        K.ENERGY_CHANGED,
        K.QUEST_COMPLETED,
        K.GUARDIAN_REVEALED,
        K.MESSAGE_RECEIVED,
        K.MESSAGE_RECEIVED,
        K.QUEST_OPENED,
    ]
    energy = rows[0]
    assert (energy.energy_before, energy.energy_after, energy.quest_id, energy.outing_id) == (
        5,
        35,
        quest.id,
        outing.id,
    )
    assert rows[2].detail == {"guardian": "wind"}
    next_quest = await open_quest(db, player)
    assert rows[-1].quest_id == next_quest.id
    # 35% stays low_energy: no mode change
    assert [event["kind"] for event in live] == [row.kind for row in rows]


async def test_reaching_50_changes_the_mode(db, iot):
    player, device = await make_linked_player(db)
    player.comm_energy = 40
    await db.commit()
    quest = await open_quest(db, player)
    outing = await make_outing(db, device, quest=quest, status="closed", result=None)
    await evaluate_outing(db, iot, outing, measurement_of("afternoon"), first_time=True)
    rows = await events(db, player.id)
    mode = [row for row in rows if row.kind == K.MODE_CHANGED]
    assert [(row.detail, row.outing_id) for row in mode] == [
        ({"mode": "connected", "device_id": "comm-1"}, outing.id)
    ]


async def test_a_recalculation_writes_no_events(db, iot):
    afternoon = await make_afternoon_with_outing(db)
    before = await kinds(db, afternoon.player.id)
    await evaluate_outing(db, iot, afternoon.outing, measurement_of("afternoon"), first_time=False)
    assert await kinds(db, afternoon.player.id) == before


async def test_reset_writes_reset_energy_and_mode(db, iot):
    player, _ = await make_linked_player(db)
    player.comm_energy = 60
    await db.commit()
    await onboarding.reset_onboarding(db, player)
    rows = await events(db, player.id)
    assert [row.kind for row in rows] == [K.ONBOARDING_RESET, K.ENERGY_CHANGED, K.MODE_CHANGED]
    assert (rows[1].energy_before, rows[1].energy_after) == (60, 5)
    assert rows[2].detail == {"mode": "unlinked", "device_id": "comm-1"}


async def test_unlink_writes_the_mode(db):
    player, device = await make_linked_player(db)
    assert await onboarding.unlink_device(db, device)
    assert await kinds(db, player.id) == [K.MODE_CHANGED]
    assert device.mode == DeviceMode.UNLINKED


async def test_test_quest_cancels_and_opens(db):
    player, _ = await make_linked_player(db)
    first = await open_quest(db, player)
    place = await make_place(db, await make_play_area(db), name="Schuur", kind="shed", lat=52.0905, lon=5.121)
    read, _ = await compass.give_test_quest(db, player, place.id, 10)
    assert await compass.stop_test_quest(db, player)
    rows = await events(db, player.id)
    assert [(row.kind, row.quest_id) for row in rows] == [
        (K.QUEST_CANCELLED, first.id),
        (K.QUEST_OPENED, read.id),
        (K.QUEST_CANCELLED, read.id),
    ]


async def test_a_rollback_forgets_the_pending_events(db, iot):
    player_id = (await make_player(db)).id
    await record_game_event(db, player_id, K.ONBOARDING_RESET, occurred_at=NOW)
    await db.rollback()
    assert await publish_pending_game_events(db, iot.hub) == 0
    assert await kinds(db, player_id) == []


async def test_deleting_the_quest_keeps_the_event(db):
    afternoon = await make_afternoon_with_outing(db)
    await db.delete(afternoon.next_quest)
    await db.commit()
    assert len(await kinds(db, afternoon.player.id)) == 7


@pytest.mark.parametrize("with_receiving", [False, True])
async def test_afternoon_factory(db, with_receiving):
    afternoon = await make_afternoon_with_outing(db, with_receiving=with_receiving)
    assert afternoon.player.comm_energy == 35
    assert afternoon.quest.status == QuestStatus.COMPLETED
    assert afternoon.next_quest.status == QuestStatus.OPEN
    assert afternoon.outing.status == "evaluated"
    assert (afternoon.receiving is not None) is with_receiving
    assert await db.scalar(select(Quest.id).where(Quest.id == afternoon.next_quest.id)) is not None
