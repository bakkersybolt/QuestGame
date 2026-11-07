"""The compass on the led ring: what a device should point to, for the app (#9) and for the topic `compass`.

`devices.compass_mode` is what the admin chose (off | north | quest). `quest` points to the place of the open
`go_to_place` quest of the linked player; the contract does not know `quest`, so the backend turns it into
`target` (with the coordinates) or `off` (no such quest, no linked player, or the place is gone or dismissed).

`publish_compass` (track A) publishes `resolve_compass_message` retained on `devices/<id>/compass`.
"""

from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.models.device import CompassMode, Device
from app.models.play_area import Place
from app.models.quest import Quest, QuestStatus
from app.schemas.device import CompassState, CompassTarget, DeviceRead
from app.services.quest_catalog import GoToPlaceParams, QuestType

MICRODEGREES = 1_000_000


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
