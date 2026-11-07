"""Everything for the console (#2) in one answer: `build_console_read`.

Display rules (build plan sprint 5, "Meters bij de start"):
- guardians: always four (fire, wind, ice, water); the name only after `revealed_at`;
- meters: nine in the order of MeterKey, a value only when working: `battery` = the last `battery_pct`,
  `movement` = "active" with telemetry in the last 5 minutes (else "idle"), `connection` = "none" when the
  communicator is offline, "weak" while `comm_energy` < 50, else "good";
- messages: the last 20, newest first.

Sprint 6: `sync.receiving` = an outing of a linked communicator is `receiving`, or a log chunk arrived in the
last SYNC_RECENT_WINDOW; `series` = the step of the open quest (or of the quest it follows up) in
ONBOARDING_SERIES; `fully_charged` = energy 100 and no open quest.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.models.device import Device, Telemetry
from app.models.guardian import Guardian, GuardianElement, GuardianStatus
from app.models.log import LogChunk, LogSession
from app.models.message import Message
from app.models.meter import Meter, MeterKey, MeterState
from app.models.outing import Outing, OutingStatus
from app.models.player import Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.schemas.console import (
    ConsoleDevice,
    ConsoleRead,
    ConsoleSeries,
    ConsoleSync,
    GuardianRead,
    MeterRead,
    PlayerMessageRead,
    QuestRead,
)
from app.schemas.player import PlayerRead
from app.services.quest_catalog import MAX_COMM_ENERGY, ONBOARDING_SERIES, series_step

# The rank on the console: a fixed text for now
RANK = "Nieuwe wachter"

# Names and colours of the guardians (game bible, GQ-stijlgids): the name shows once a guardian is revealed
GUARDIAN_NAMES: dict[GuardianElement, str] = {
    GuardianElement.FIRE: "Firo",
    GuardianElement.WIND: "Wian",
    GuardianElement.ICE: "Ysa",
    GuardianElement.WATER: "Nera",
}
GUARDIAN_COLORS: dict[GuardianElement, str] = {
    GuardianElement.FIRE: "#F4421D",
    GuardianElement.WIND: "#B98CEA",
    GuardianElement.ICE: "#92DFF2",
    GuardianElement.WATER: "#2F86DA",
}

MESSAGE_LIMIT = 20
MOVEMENT_WINDOW = timedelta(minutes=5)
# Below this communication energy the connection is weak
WEAK_CONNECTION_BELOW = 50
# How many of the newest telemetry rows are searched for a `battery_pct`
BATTERY_LOOKBACK = 20
# `sync.receiving` is also true while chunks arrived this recently (e.g. indoor minutes, before an outing)
SYNC_RECENT_WINDOW = timedelta(minutes=3)

MOVEMENT_ACTIVE = "active"
MOVEMENT_IDLE = "idle"
CONNECTION_NONE = "none"
CONNECTION_WEAK = "weak"
CONNECTION_GOOD = "good"


class NoLinkedDeviceError(Exception):
    """The player has no linked communicator yet: GET /console answers 409."""


def _utc(moment: datetime) -> datetime:
    """SQLite gives naive datetimes back; they are UTC."""
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


async def linked_device(db: AsyncSession, player_id: int) -> Device | None:
    """The communicator of this player; with more than one the most recently seen."""
    devices = (await db.scalars(select(Device).where(Device.player_id == player_id))).all()
    if not devices:
        return None
    oldest = datetime.min.replace(tzinfo=UTC)
    return max(devices, key=lambda d: (_utc(d.last_seen_at) if d.last_seen_at else oldest, -d.id))


async def is_linked_to(db: AsyncSession, device_id: str, player_id: int) -> bool:
    """True if the device with this `device_id` is linked to this player (fresh from the database)."""
    owner = await db.scalar(select(Device.player_id).where(Device.device_id == device_id))
    return owner == player_id


def _guardians(rows: list[Guardian]) -> list[GuardianRead]:
    by_element = {row.element: row for row in rows}
    reads = []
    for element in GuardianElement:
        row = by_element.get(element)
        revealed = row is not None and row.revealed_at is not None
        reads.append(
            GuardianRead(
                element=element,
                status=GuardianStatus(row.status) if row else GuardianStatus.OFFLINE,
                name=GUARDIAN_NAMES[element] if revealed else None,
            )
        )
    return reads


async def _latest_telemetry(db: AsyncSession, device: Device) -> list[Telemetry]:
    query = (
        select(Telemetry)
        .where(Telemetry.device_pk == device.id)
        .order_by(Telemetry.received_at.desc(), Telemetry.id.desc())
        .limit(BATTERY_LOOKBACK)
    )
    return list((await db.scalars(query)).all())


def _battery(telemetry: list[Telemetry]) -> int | None:
    for row in telemetry:
        value = row.data.get("battery_pct") if isinstance(row.data, dict) else None
        if isinstance(value, int | float) and not isinstance(value, bool):
            return max(0, min(100, round(value)))
    return None


def _meter_value(
    key: MeterKey, player: Player, device: Device, telemetry: list[Telemetry], now: datetime
) -> int | str | None:
    if key == MeterKey.BATTERY:
        return _battery(telemetry)
    if key == MeterKey.MOVEMENT:
        recent = bool(telemetry) and now - _utc(telemetry[0].received_at) <= MOVEMENT_WINDOW
        return MOVEMENT_ACTIVE if recent else MOVEMENT_IDLE
    if key == MeterKey.CONNECTION:
        if not device.online:
            return CONNECTION_NONE
        return CONNECTION_WEAK if player.comm_energy < WEAK_CONNECTION_BELOW else CONNECTION_GOOD
    return None


def _meters(
    rows: list[Meter], player: Player, device: Device, telemetry: list[Telemetry], now: datetime
) -> list[MeterRead]:
    states = {row.key: MeterState(row.state) for row in rows}
    reads = []
    for key in MeterKey:
        state = states.get(key, MeterState.NEEDS_REPAIR)
        value = _meter_value(key, player, device, telemetry, now) if state == MeterState.WORKING else None
        reads.append(MeterRead(key=key, state=state, value=value))
    return reads


async def build_console_read(db: AsyncSession, player_id: int, now: datetime | None = None) -> ConsoleRead:
    """Player, rank, energy, guardians, meters with values, the open quest, the last 20 messages (newest
    first) and the linked communicator. Raises NoLinkedDeviceError without a linked communicator."""
    now = now or datetime.now(UTC)
    player = await db.get(Player, player_id, populate_existing=True)
    device = await linked_device(db, player_id) if player is not None else None
    if player is None or device is None:
        raise NoLinkedDeviceError

    guardians = (await db.scalars(select(Guardian).where(Guardian.player_id == player_id))).all()
    meters = (await db.scalars(select(Meter).where(Meter.player_id == player_id))).all()
    quest = await db.scalar(
        select(Quest)
        .where(Quest.player_id == player_id, Quest.status == QuestStatus.OPEN)
        .order_by(Quest.created_at.desc(), Quest.id.desc())
        .limit(1)
    )
    messages = (
        await db.scalars(
            select(Message)
            .where(Message.player_id == player_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(MESSAGE_LIMIT)
        )
    ).all()
    telemetry = await _latest_telemetry(db, device)

    return ConsoleRead(
        player=PlayerRead.model_validate(player),
        rank=RANK,
        guardians=_guardians(list(guardians)),
        meters=_meters(list(meters), player, device, telemetry, now),
        quest=QuestRead.model_validate(quest) if quest is not None else None,
        messages=[PlayerMessageRead.model_validate(m) for m in messages],
        device=ConsoleDevice.model_validate(device),
        sync=await _sync(db, player_id, now),
        series=await _series(db, quest),
        fully_charged=player.comm_energy >= MAX_COMM_ENERGY and quest is None,
    )


async def _sync(db: AsyncSession, player_id: int, now: datetime) -> ConsoleSync:
    """Whether the log of the linked communicator(s) is coming in: an outing still `receiving`, or a chunk in
    the last SYNC_RECENT_WINDOW. `chunks_pending` counts the chunks of the receiving outings (from their
    first minute on); without one, the chunks of that recent window."""
    device_pks = select(Device.id).where(Device.player_id == player_id)
    last_chunk_at = await db.scalar(
        select(func.max(LogChunk.received_at))
        .join(LogSession, LogChunk.log_session_id == LogSession.id)
        .where(LogSession.device_pk.in_(device_pks))
    )
    receiving_outings = (
        await db.scalars(
            select(Outing).where(Outing.device_pk.in_(device_pks), Outing.status == OutingStatus.RECEIVING)
        )
    ).all()
    recent = last_chunk_at is not None and now - _utc(last_chunk_at) <= SYNC_RECENT_WINDOW
    if not receiving_outings and not recent:
        return ConsoleSync(receiving=False, chunks_pending=0, last_chunk_at=last_chunk_at)

    pending = 0
    for outing in receiving_outings:
        pending += await _chunks_since(db, outing)
    if not receiving_outings:
        pending = (
            await db.scalar(
                select(func.count(LogChunk.id))
                .join(LogSession, LogChunk.log_session_id == LogSession.id)
                .where(
                    LogSession.device_pk.in_(device_pks),
                    LogChunk.received_at >= now - SYNC_RECENT_WINDOW,
                )
            )
            or 0
        )
    return ConsoleSync(receiving=True, chunks_pending=pending, last_chunk_at=last_chunk_at)


async def _chunks_since(db: AsyncSession, outing: Outing) -> int:
    """The chunks of the session of `outing` that end after its first minute starts (a chunk is at most one
    minute: LOG_CHUNK_MAX_SECONDS)."""
    if outing.log_session_id is None:
        return 0
    session = await db.get(LogSession, outing.log_session_id)
    if session is None or session.boot_epoch is None:
        return 0
    offset_ms = round((_utc(outing.started_at).timestamp() - session.boot_epoch) * 1000)
    count = await db.scalar(
        select(func.count(LogChunk.id)).where(
            LogChunk.log_session_id == session.id,
            LogChunk.start_ms > offset_ms - contract.LOG_CHUNK_MAX_SECONDS * 1000,
        )
    )
    return count or 0


async def root_quest(db: AsyncSession, quest: Quest) -> Quest:
    """The quest at the top of a chain of follow-ups (`parent_quest_id`); the quest itself when it is none."""
    root = quest
    seen = {quest.id}
    while root.parent_quest_id is not None:
        parent = await db.get(Quest, root.parent_quest_id)
        if parent is None or parent.id in seen:
            break
        seen.add(parent.id)
        root = parent
    return root


async def _series(db: AsyncSession, quest: Quest | None) -> ConsoleSeries | None:
    """`{step, total}` when the open quest is a step of ONBOARDING_SERIES (or a follow-up of one)."""
    if quest is None:
        return None
    root = await root_quest(db, quest)
    if root.source != QuestSource.ONBOARDING:
        return None
    step = series_step(root.quest_type, root.params)
    return ConsoleSeries(step=step, total=len(ONBOARDING_SERIES)) if step is not None else None


class MessageNotFoundError(Exception):
    """No message with this id for this player (404)."""


async def mark_message_read(
    db: AsyncSession, player_id: int, message_id: int, now: datetime | None = None
) -> None:
    """Sets `read_at` (once; reading again keeps the first moment). Raises MessageNotFoundError when the
    message does not exist or belongs to another player."""
    message = await db.get(Message, message_id)
    if message is None or message.player_id != player_id:
        raise MessageNotFoundError
    if message.read_at is None:
        message.read_at = now or datetime.now(UTC)
        await db.commit()
