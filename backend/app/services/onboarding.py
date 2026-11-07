"""Linking a communicator to the player (first player login) and starting the onboarding over.

See "Koppelen" and "Reset onboarding" in the sprint 5 build plan. These functions commit; the caller then
publishes the mode (`app.iot.service.publish_mode`) and calls `notify_console`. The backend sends no
`play_phrase`: the communicator speaks itself when its mode changes.
"""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device, DeviceMode
from app.models.guardian import Guardian, GuardianElement, GuardianStatus
from app.models.message import Message, MessageKind
from app.models.meter import WORKING_AT_START, Meter, MeterKey, MeterState
from app.models.player import START_COMM_ENERGY, Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.services.quest_catalog import (
    ONBOARDING_QUEST_INSTRUCTION,
    ONBOARDING_QUEST_PARAMS,
    ONBOARDING_QUEST_REWARD,
    ONBOARDING_QUEST_TYPE,
    validate_params,
)

# The season (and so the buddy) follows the date where the game is played
LOCAL_ZONE = ZoneInfo("Europe/Amsterdam")

# The first message, from the communicator itself (no guardian)
ENERGY_LOW_TEMPLATE = "onboarding_energy_low"
ENERGY_LOW_TEXT = "Communicatie-energie laag! Laad op door buiten te rennen."

# Below this communication energy the head shows `low_energy` (connection meter "weak")
LOW_ENERGY_BELOW = 50

# Meteorological seasons by their first month: Mar-May water, Jun-Aug fire, Sep-Nov wind, Dec-Feb ice
_SEASON_ELEMENTS = {
    3: GuardianElement.WATER,
    6: GuardianElement.FIRE,
    9: GuardianElement.WIND,
    12: GuardianElement.ICE,
}

_ONBOARDING_MODELS: tuple[type[Guardian] | type[Meter] | type[Message] | type[Quest], ...] = (
    Guardian,
    Meter,
    Message,
    Quest,
)


def season_element(day: date) -> GuardianElement:
    """The buddy element of the meteorological season of `day`."""
    first_month = day.month - (day.month % 3)
    return _SEASON_ELEMENTS[first_month or 12]


def mode_for_energy(comm_energy: int) -> DeviceMode:
    """The mode of a linked communicator for this communication energy."""
    return DeviceMode.LOW_ENERGY if comm_energy < LOW_ENERGY_BELOW else DeviceMode.CONNECTED


def _onboarding_rows(player_id: int) -> list[Guardian | Meter | Quest | Message]:
    """The rows of a new onboarding: four guardians, nine meters, the first quest and the first message."""
    rows: list[Guardian | Meter | Quest | Message] = [
        Guardian(player_id=player_id, element=element, status=GuardianStatus.OFFLINE)
        for element in GuardianElement
    ]
    rows += [
        Meter(
            player_id=player_id,
            key=key,
            state=MeterState.WORKING if key in WORKING_AT_START else MeterState.NEEDS_REPAIR,
        )
        for key in MeterKey
    ]
    rows.append(
        Quest(
            player_id=player_id,
            source=QuestSource.ONBOARDING,
            quest_type=ONBOARDING_QUEST_TYPE,
            params=validate_params(ONBOARDING_QUEST_TYPE, ONBOARDING_QUEST_PARAMS),
            instruction=ONBOARDING_QUEST_INSTRUCTION,
            energy_reward=ONBOARDING_QUEST_REWARD,
            status=QuestStatus.OPEN,
        )
    )
    rows.append(
        Message(
            player_id=player_id,
            guardian_element=None,
            kind=MessageKind.TEXT,
            template_key=ENERGY_LOW_TEMPLATE,
            text=ENERGY_LOW_TEXT,
            clarity=100,
        )
    )
    return rows


async def _lock_player(db: AsyncSession, player_id: int) -> Player:
    """The player row, fresh and locked until the commit (two logins at once link only once; SQLite ignores
    the lock, it has one writer anyway)."""
    player = await db.scalar(
        select(Player)
        .where(Player.id == player_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if player is None:
        raise LookupError(f"player {player_id} does not exist")
    return player


async def _clear_onboarding(db: AsyncSession, player_id: int) -> None:
    """Deletes guardians, meters, messages and quests of the player."""
    for model in _ONBOARDING_MODELS:
        await db.execute(delete(model).where(model.player_id == player_id))


async def link_device(db: AsyncSession, device: Device, player: Player, now: datetime | None = None) -> None:
    """In one transaction: device.player_id, onboarded_at and buddy_element, comm_energy 5, four guardians,
    nine meters, the first quest, the message of the communicator, and device.mode = low_energy.

    A player who is already onboarded (e.g. a second communicator) keeps everything: only the device is
    linked, with the mode for the current energy.
    """
    player = await _lock_player(db, player.id)
    if player.onboarded_at is None:
        now = now or datetime.now(UTC)
        # Leftovers (there should be none after a reset) would collide with the unique constraints
        await _clear_onboarding(db, player.id)
        player.onboarded_at = now
        player.buddy_element = season_element(now.astimezone(LOCAL_ZONE).date())
        player.comm_energy = START_COMM_ENERGY
        db.add_all(_onboarding_rows(player.id))
    device.player_id = player.id
    device.mode = mode_for_energy(player.comm_energy)
    await db.commit()
    await db.refresh(device)
    await db.refresh(player)


async def reset_onboarding(db: AsyncSession, player: Player) -> list[Device]:
    """Removes guardians, meters, messages and quests, sets comm_energy 5 and onboarded_at None, unlinks the
    communicator(s) and sets their mode to unlinked (the code stays). Returns the devices whose mode changed,
    for `publish_mode`."""
    player = await _lock_player(db, player.id)
    await _clear_onboarding(db, player.id)
    player.comm_energy = START_COMM_ENERGY
    player.onboarded_at = None
    player.buddy_element = None
    devices = (await db.scalars(select(Device).where(Device.player_id == player.id))).all()
    changed = [device for device in devices if device.mode != DeviceMode.UNLINKED]
    for device in devices:
        device.player_id = None
        device.mode = DeviceMode.UNLINKED
    await db.commit()
    for device in devices:
        await db.refresh(device)
    await db.refresh(player)
    return changed


async def unlink_device(db: AsyncSession, device: Device) -> bool:
    """Unlinks one communicator and sets its mode to unlinked; the code and the data of the player stay.
    Returns True if its mode changed (publish it then); a device that is not linked stays as it is."""
    mode_changed = device.mode != DeviceMode.UNLINKED
    if device.player_id is None and not mode_changed:
        return False
    device.player_id = None
    device.mode = DeviceMode.UNLINKED
    await db.commit()
    await db.refresh(device)
    return mode_changed
