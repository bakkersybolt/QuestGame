"""The compass on the led ring: what a device should point to, for the app (#9) and for the topic `compass`.

`devices.compass_mode` is what the admin chose (off | north | quest). `quest` points to the place of the open
`go_to_place` quest of the linked player; the contract does not know `quest`, so the backend turns it into
`target` (with the coordinates) or `off` (no such quest, no linked player, or the place is gone or dismissed).

`app.iot.service.publish_compass` publishes `resolve_compass_message` retained on `devices/<id>/compass`.
The test quest of #9 (`give_test_quest`, `stop_test_quest`) lives here too: it exists to try the compass.
These functions commit; the caller publishes the compass of the devices they return.
"""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.models.device import CompassMode, Device
from app.models.game_event import GameEventKind
from app.models.play_area import Place
from app.models.player import Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.schemas.device import CompassState, CompassTarget, DeviceRead
from app.schemas.player import TestQuestRead
from app.services.game_events import record_game_event
from app.services.quest_catalog import (
    GO_TO_PLACE_REWARD,
    GoToPlaceParams,
    QuestType,
    go_to_place_instruction,
    validate_params,
)

MICRODEGREES = 1_000_000


class PlaceGone(LookupError):
    """The place does not exist (any more) or is dismissed (404)."""


class NoLinkedDevice(RuntimeError):
    """No communicator is linked to the player (409)."""


async def _quest_target(db: AsyncSession, device: Device) -> tuple[Quest, Place, int] | None:
    """The open go_to_place quest of the linked player with its place and radius; None without one."""
    if device.player_id is None:
        return None
    quest = await db.scalar(
        select(Quest)
        .where(Quest.player_id == device.player_id, Quest.status == QuestStatus.OPEN)
        .order_by(Quest.id.desc())
        .limit(1)
    )
    if quest is None or quest.quest_type != QuestType.GO_TO_PLACE or quest.place_id is None:
        return None
    place = await db.get(Place, quest.place_id)
    if place is None or place.dismissed:
        return None
    try:
        params = GoToPlaceParams.model_validate(quest.params)
    except ValidationError:
        return None
    return quest, place, params.radius_m


async def build_compass_state(db: AsyncSession, device: Device) -> CompassState:
    """The compass of `device` for the app: the chosen mode and, with `quest`, the target (or null)."""
    mode = CompassMode(device.compass_mode)
    target = None
    if mode == CompassMode.QUEST:
        found = await _quest_target(db, device)
        if found is not None:
            quest, place, radius_m = found
            target = CompassTarget(
                quest_id=quest.id, place_id=place.id, place_name=place.name, radius_m=radius_m
            )
    return CompassState(mode=mode, target=target)


async def resolve_compass_message(db: AsyncSession, device: Device) -> dict[str, Any]:
    """The message for the retained topic `compass` (contract.Compass), as a dict ready to publish."""
    mode = CompassMode(device.compass_mode)
    message: dict[str, Any] = {"v": contract.VERSION, "mode": contract.COMPASS_OFF}
    if mode == CompassMode.NORTH:
        message["mode"] = contract.COMPASS_NORTH
    elif mode == CompassMode.QUEST:
        found = await _quest_target(db, device)
        if found is not None:
            _, place, radius_m = found
            message = {
                "v": contract.VERSION,
                "mode": contract.COMPASS_TARGET,
                "lat_e6": round(place.lat * MICRODEGREES),
                "lon_e6": round(place.lon * MICRODEGREES),
                "radius_m": radius_m,
            }
    # Checked against the contract, so a wrong message never reaches a device
    return contract.Compass.model_validate(message).model_dump(exclude_none=True)


async def device_read(db: AsyncSession, device: Device) -> DeviceRead:
    """DeviceRead with its compass; use this wherever a device goes out (compass is not a column)."""
    fields = {name: getattr(device, name) for name in DeviceRead.model_fields if name != "compass"}
    return DeviceRead.model_validate({**fields, "compass": await build_compass_state(db, device)})


async def devices_of_player(db: AsyncSession, player_id: int) -> Sequence[Device]:
    """The communicators linked to the player (their compass follows the open quest of the player)."""
    return (
        await db.scalars(select(Device).where(Device.player_id == player_id).order_by(Device.device_id))
    ).all()


async def devices_pointing_to_place(db: AsyncSession, place_id: int) -> Sequence[Device]:
    """The devices in mode `quest` whose player has an open go_to_place quest to this place.

    Look them up before a place is moved or deleted (a deleted place no longer links to its quest), and
    publish their compass after the change.
    """
    players = select(Quest.player_id).where(
        Quest.status == QuestStatus.OPEN,
        Quest.quest_type == QuestType.GO_TO_PLACE,
        Quest.place_id == place_id,
    )
    return (
        await db.scalars(
            select(Device)
            .where(Device.player_id.in_(players), Device.compass_mode == CompassMode.QUEST)
            .order_by(Device.device_id)
        )
    ).all()


async def _cancel_open_quests(db: AsyncSession, player_id: int, source: QuestSource | None = None) -> int:
    """Sets the open quests of the player (of `source` only, if given) to cancelled; returns how many."""
    query = select(Quest).where(Quest.player_id == player_id, Quest.status == QuestStatus.OPEN)
    if source is not None:
        query = query.where(Quest.source == source)
    quests = (await db.scalars(query)).all()
    now = datetime.now(UTC)
    for quest in quests:
        quest.status = QuestStatus.CANCELLED
        await record_game_event(
            db, player_id, GameEventKind.QUEST_CANCELLED, occurred_at=now, quest_id=quest.id
        )
    return len(quests)


async def give_test_quest(
    db: AsyncSession, player: Player, place_id: int, radius_m: int
) -> tuple[TestQuestRead, Sequence[Device]]:
    """A go_to_place quest (source `test`) to the place; an open quest becomes `cancelled` first (at most one
    is open). Returns the quest and the linked devices (publish their compass).

    PlaceGone when the place does not exist or is dismissed, NoLinkedDevice without a linked communicator.
    """
    place = await db.get(Place, place_id)
    if place is None or place.dismissed:
        raise PlaceGone(place_id)
    devices = await devices_of_player(db, player.id)
    if not devices:
        raise NoLinkedDevice(player.id)
    await _cancel_open_quests(db, player.id)
    params = validate_params(QuestType.GO_TO_PLACE, {"place_id": place.id, "radius_m": radius_m})
    quest = Quest(
        player_id=player.id,
        source=QuestSource.TEST,
        quest_type=QuestType.GO_TO_PLACE,
        params=params,
        place_id=place.id,
        instruction=go_to_place_instruction(place.name),
        energy_reward=GO_TO_PLACE_REWARD,
        status=QuestStatus.OPEN,
    )
    db.add(quest)
    await db.flush()
    await record_game_event(
        db,
        player.id,
        GameEventKind.QUEST_OPENED,
        occurred_at=datetime.now(UTC),
        quest_id=quest.id,
        detail={"source": quest.source, "quest_type": quest.quest_type},
    )
    await db.commit()
    await db.refresh(quest)
    read = TestQuestRead(
        id=quest.id,
        place_id=place.id,
        place_name=place.name,
        radius_m=params["radius_m"],
        instruction=quest.instruction,
    )
    return read, devices


async def stop_test_quest(db: AsyncSession, player: Player) -> bool:
    """Sets the open test quest to `cancelled`; False when there was none (another open quest, e.g. the
    onboarding quest, stays open). Publish the compass of `devices_of_player` after True."""
    if not await _cancel_open_quests(db, player.id, QuestSource.TEST):
        return False
    await db.commit()
    return True
