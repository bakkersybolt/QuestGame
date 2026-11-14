"""#12 Metingen (sprint 6b, plak 33): the tiles "Nu" and the timeline, admin only.

The sensor lanes come from `sensor_minutes` (aggregated per resolution) plus the telemetry; the derived lane
from the same minutes (outdoor score), the log chunks (run stretches with the active settings) and the
outings; the game lane from `game_events`. No positions (privacy): only the keys of the minutes and the
numeric telemetry values.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.iot import contract
from app.models.device import Device, Telemetry
from app.models.game_event import GameEvent, GameEventKind
from app.models.log import LogChunk, LogSession
from app.models.outing import Outing, OutingStatus
from app.models.player import Player
from app.models.quest import Quest, QuestStatus
from app.models.sensor_minute import SensorMinute
from app.schemas.metrics import (
    GameState,
    MetricsNowRead,
    NowBattery,
    NowDevice,
    NowEnergy,
    NowQuest,
    NowSensors,
    OutdoorScoreSlot,
    Resolution,
    SensorSlot,
    SlotWeather,
    TimelineDerived,
    TimelineGame,
    TimelineOuting,
    TimelineRead,
    TimelineRun,
    UpcomingQuest,
    ValueStats,
    default_resolution,
)
from app.schemas.outing import ActivityCounts
from app.services import outings as outing_service
from app.services.game_events import build_game_event_read
from app.services.game_settings_defs import GameSettingsValues, active_settings
from app.services.outings import epoch, from_epoch, utc
from app.services.quest_catalog import ONBOARDING_QUEST_PARAMS, ONBOARDING_SERIES, QuestType, series_step

# How far back the battery estimate looks, and how many telemetry rows it reads at most
BATTERY_WINDOW = timedelta(hours=3)
BATTERY_ROWS = 500

# Components that count as "not ok" on the tile (unchecked and disabled are no fault)
FAULT_STATES = ("missing", "error")
COMPONENT_LABELS: dict[str, str] = {
    "imu": "Bewegingssensor",
    "compass": "Kompas",
    "climate": "Klimaatsensor",
    "gps": "GPS",
    "battery": "Batterij",
    "camera": "Camera",
    "storage": "Opslag",
    "microphone": "Microfoon",
    "speaker": "Speaker",
    "led_ring": "Ledring",
    "keypad": "Toetsen",
    "button": "Knop",
}
STATE_LABELS: dict[str, str] = {"missing": "niet gevonden", "error": "fout"}

# Events that close a quest: the open quest at `from` is replayed from these
QUEST_CLOSED_KINDS = (
    GameEventKind.QUEST_COMPLETED,
    GameEventKind.QUEST_PARTIAL,
    GameEventKind.QUEST_CANCELLED,
)


class DeviceNotFoundError(Exception):
    """`device` names a communicator that does not exist: 404."""


# --- Shared lookups ---------------------------------------------------------------------------------------


def _seen(device: Device) -> datetime:
    return utc(device.last_seen_at) if device.last_seen_at else datetime.min.replace(tzinfo=UTC)


async def the_device(db: AsyncSession, device_id: str | None = None) -> Device | None:
    """The communicator `device_id` (DeviceNotFoundError when unknown), else the one communicator: a linked
    one before an unlinked one, then the most recently seen. None without any communicator."""
    if device_id is not None:
        device = await db.scalar(select(Device).where(Device.device_id == device_id))
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device
    devices = (await db.scalars(select(Device))).all()
    if not devices:
        return None
    return max(devices, key=lambda d: (d.player_id is not None, _seen(d), -d.id))


async def _the_player(db: AsyncSession, device: Device | None) -> Player | None:
    if device is not None and device.player_id is not None:
        return await db.get(Player, device.player_id)
    return await db.scalar(select(Player).order_by(Player.id).limit(1))


async def _open_quest(db: AsyncSession, player_id: int) -> Quest | None:
    return await db.scalar(
        select(Quest)
        .where(Quest.player_id == player_id, Quest.status == QuestStatus.OPEN)
        .order_by(Quest.created_at.desc(), Quest.id.desc())
        .limit(1)
    )


def upcoming_quests(open_quest: Quest | None, cfg: GameSettingsValues) -> list[UpcomingQuest]:
    """The steps of the series that come after the open quest: after the first onboarding quest the whole
    series, after step k the steps k+1..; nothing outside the series."""
    if open_quest is None:
        return []
    step = series_step(open_quest.quest_type, open_quest.params)
    if step is None:
        first = (
            open_quest.quest_type == QuestType.RUN_INTERVALS
            and dict(open_quest.params) == ONBOARDING_QUEST_PARAMS
            and open_quest.parent_quest_id is None
        )
        if not first:
            return []
        step = 0
    return [
        UpcomingQuest(quest_type=s.quest_type, instruction=s.instruction, reward=cfg.series_rewards[i])
        for i, s in enumerate(ONBOARDING_SERIES)
        if i >= step
    ]


# --- GET /metrics/now ---------------------------------------------------------------------------------------


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value)


def battery_estimate(rows: Sequence[Telemetry]) -> NowBattery | None:
    """The last `battery_pct` (rows newest first) and the hours left at the fall of the last BATTERY_WINDOW;
    None without a measurement, `hours_left` None when the battery does not fall."""
    points = [
        (utc(row.received_at), pct)
        for row in rows
        if isinstance(row.data, dict) and (pct := _number(row.data.get("battery_pct"))) is not None
    ]
    if not points:
        return None
    last_at, last_pct = points[0]
    window = [(at, pct) for at, pct in points if last_at - at <= BATTERY_WINDOW]
    first_at, first_pct = window[-1]
    hours = (last_at - first_at).total_seconds() / 3600
    hours_left = None
    if hours > 0 and first_pct > last_pct:
        hours_left = round(last_pct / ((first_pct - last_pct) / hours), 1)
    return NowBattery(pct=max(0, min(100, round(last_pct))), measured_at=last_at, hours_left=hours_left)


def sensors_not_ok(components: dict[str, Any] | None) -> NowSensors:
    faults = [
        (key, value)
        for key, value in (components or {}).items()
        if isinstance(value, dict) and value.get("state") in FAULT_STATES
    ]
    if not faults:
        return NowSensors(not_ok=0, first=None)
    key, value = faults[0]
    label = COMPONENT_LABELS.get(key, key)
    return NowSensors(not_ok=len(faults), first=f"{label}: {STATE_LABELS[value['state']]}")


async def metrics_now(db: AsyncSession) -> MetricsNowRead:
    device = await the_device(db)
    player = await _the_player(db, device)
    now_device = battery = None
    if device is not None:
        now_device = NowDevice(
            device_id=device.device_id,
            name=device.name,
            online=device.online,
            last_seen_at=device.last_seen_at,
            firmware=device.firmware,
        )
        rows = (
            await db.scalars(
                select(Telemetry)
                .where(Telemetry.device_pk == device.id)
                .order_by(Telemetry.received_at.desc(), Telemetry.id.desc())
                .limit(BATTERY_ROWS)
            )
        ).all()
        battery = battery_estimate(rows)
    energy = quest = None
    if player is not None:
        last_change = await db.scalar(
            select(GameEvent)
            .where(GameEvent.player_id == player.id, GameEvent.kind == GameEventKind.ENERGY_CHANGED)
            .order_by(GameEvent.occurred_at.desc(), GameEvent.id.desc())
            .limit(1)
        )
        energy = NowEnergy(
            value=player.comm_energy,
            last_change=build_game_event_read(last_change) if last_change else None,
        )
        open_quest = await _open_quest(db, player.id)
        if open_quest is not None:
            step = series_step(open_quest.quest_type, open_quest.params)
            quest = NowQuest(
                id=open_quest.id,
                quest_type=open_quest.quest_type,
                instruction=open_quest.instruction,
                reward=open_quest.energy_reward,
                series_step=step,
                series_total=len(ONBOARDING_SERIES) if step is not None else None,
            )
    return MetricsNowRead(
        device=now_device,
        energy=energy,
        quest=quest,
        battery=battery,
        sensors=sensors_not_ok(device.components if device else None),
    )


# --- GET /metrics/timeline ---------------------------------------------------------------------------------

SLOT_SECONDS = {Resolution.MINUTE: 60, Resolution.QUARTER: 900, Resolution.HOUR: 3600, Resolution.DAY: 86400}


def slot_start(moment: datetime, resolution: Resolution) -> datetime:
    """The start of the UTC slot of `moment`."""
    size = SLOT_SECONDS[resolution]
    return from_epoch(epoch(moment) // size * size)


@dataclass
class _Slot:
    minutes: int = 0
    activity: dict[str, int] = field(default_factory=lambda: {"s": 0, "w": 0, "r": 0})
    steps: int = 0
    # key -> (sum of averages, count, min, max); a key with only nulls has count 0
    values: dict[str, list[float]] = field(default_factory=dict)
    scores: list[float] = field(default_factory=list)
    temps: list[float] = field(default_factory=list)
    humidities: list[float] = field(default_factory=list)

    def add_value(self, key: str, avg: float | None, low: float | None, high: float | None) -> None:
        stats = self.values.setdefault(key, [0.0, 0, float("inf"), float("-inf")])
        if avg is None:
            return
        stats[0] += avg
        stats[1] += 1
        stats[2] = min(stats[2], avg if low is None else low)
        stats[3] = max(stats[3], avg if high is None else high)

    def read_values(self) -> dict[str, ValueStats | None]:
        return {
            key: ValueStats(avg=round(total / count, 2), min=low, max=high) if count else None
            for key, (total, count, low, high) in sorted(self.values.items())
        }


def _mean(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def aggregate(
    minutes: Iterable[SensorMinute], telemetry: Iterable[Telemetry], resolution: Resolution
) -> tuple[list[SensorSlot], list[OutdoorScoreSlot]]:
    """The sensor slots and outdoor score per slot. Activity is the mean seconds per minute with a line (so a
    coarse slot still reads 0-60), steps the sum, values avg/min/max over the minutes and telemetry rows."""
    slots: dict[datetime, _Slot] = {}
    minute_keys: dict[datetime, set[str]] = {}
    for row in minutes:
        start = slot_start(row.minute, resolution)
        slot = slots.setdefault(start, _Slot())
        slot.minutes += 1
        for code in slot.activity:
            slot.activity[code] += int((row.activity or {}).get(code, 0))
        slot.steps += row.steps
        for key, stats in (row.values or {}).items():
            minute_keys.setdefault(start, set()).add(key)
            if isinstance(stats, dict):
                slot.add_value(
                    key, _number(stats.get("avg")), _number(stats.get("min")), _number(stats.get("max"))
                )
            else:
                slot.add_value(key, None, None, None)
        if row.outdoor_score is not None:
            slot.scores.append(row.outdoor_score)
        weather = row.weather or {}
        if (temp := _number(weather.get("temp_c"))) is not None:
            slot.temps.append(temp)
        if (humidity := _number(weather.get("humidity"))) is not None:
            slot.humidities.append(humidity)
    for row in telemetry:
        if not isinstance(row.data, dict):
            continue
        start = slot_start(row.received_at, resolution)
        slot = slots.setdefault(start, _Slot())
        for key, raw in row.data.items():
            value = _number(raw)
            # The log minutes measure these keys per second: telemetry only fills what they lack
            if value is None or key in minute_keys.get(start, set()):
                continue
            slot.add_value(key, value, value, value)
    sensors: list[SensorSlot] = []
    scores: list[OutdoorScoreSlot] = []
    for start in sorted(slots):
        slot = slots[start]
        per_minute = max(slot.minutes, 1)
        temp, humidity = _mean(slot.temps), _mean(slot.humidities)
        sensors.append(
            SensorSlot(
                start=start,
                activity=ActivityCounts(**{code: round(n / per_minute) for code, n in slot.activity.items()}),
                steps=slot.steps,
                values=slot.read_values(),
                weather=SlotWeather(temp_c=temp, humidity=humidity)
                if temp is not None or humidity is not None
                else None,
            )
        )
        if slot.minutes:
            score = _mean(slot.scores)
            scores.append(
                OutdoorScoreSlot(start=start, outdoor_score=None if score is None else round(score, 2))
            )
    return sensors, scores


def _required_run_seconds(start: datetime, outings: Sequence[Outing]) -> int:
    """The seconds a run must last: those of the run_intervals quest of the outing it is in, else those of
    the first onboarding quest."""
    for outing in outings:
        quest = outing.quest
        if quest is None or quest.quest_type != QuestType.RUN_INTERVALS:
            continue
        ended = utc(outing.ended_at) if outing.ended_at else None
        if utc(outing.started_at) <= start and (ended is None or start < ended):
            return int(quest.params.get("seconds", ONBOARDING_QUEST_PARAMS["seconds"]))
    return int(ONBOARDING_QUEST_PARAMS["seconds"])


async def run_stretches(
    db: AsyncSession,
    device: Device,
    start: datetime,
    end: datetime,
    outings: Sequence[Outing],
    cfg: GameSettingsValues,
) -> list[TimelineRun]:
    """The run stretches in the log of the device in [start, end), with the active settings."""
    since, until = epoch(start), epoch(end)
    sessions = (
        await db.scalars(
            select(LogSession).where(LogSession.device_pk == device.id, LogSession.boot_epoch.is_not(None))
        )
    ).all()
    runs: list[TimelineRun] = []
    for session in sessions:
        lines = await outing_service.load_lines(db, session, since=since, until=until)
        if not lines.seconds:
            continue
        first, last = min(lines.seconds), max(lines.seconds)
        span = "".join(lines.seconds.get(second, ("-", 0))[0] for second in range(first, last + 1))
        for offset, duration in outing_service.stretches(span, contract.ACTIVITY_RUN, cfg.max_gap_seconds):
            run_start = from_epoch(first + offset)
            required = _required_run_seconds(run_start, outings)
            runs.append(
                TimelineRun(
                    start=run_start,
                    end=from_epoch(first + offset + duration),
                    counts=duration >= required - cfg.run_tolerance_s,
                )
            )
    return sorted(runs, key=lambda run: run.start)


def as_utc(moment: datetime) -> datetime:
    """SQLite returns naive datetimes; treat them as UTC."""
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


async def _log_received(db: AsyncSession, outings: list[Outing]) -> dict[int, datetime]:
    """Per outing: when the first log chunk of its session arrived after the outing ended ("log binnen")."""
    ended = [o for o in outings if o.log_session_id is not None and o.ended_at is not None]
    if not ended:
        return {}
    earliest = min(o.ended_at for o in ended if o.ended_at is not None)
    rows = (
        await db.execute(
            select(LogChunk.log_session_id, LogChunk.received_at)
            .where(LogChunk.log_session_id.in_({o.log_session_id for o in ended}))
            .where(LogChunk.received_at >= earliest)
        )
    ).all()
    found: dict[int, datetime] = {}
    for outing in ended:
        assert outing.ended_at is not None
        times = [
            as_utc(received)
            for session_id, received in rows
            if session_id == outing.log_session_id and as_utc(received) >= as_utc(outing.ended_at)
        ]
        if times:
            found[outing.id] = min(times)
    return found


def _timeline_outing(outing: Outing, log_received_at: datetime | None = None) -> TimelineOuting:
    result = outing.result
    evaluated = outing.status == OutingStatus.EVALUATED and result is not None
    return TimelineOuting(
        id=outing.id,
        started_at=outing.started_at,
        ended_at=outing.ended_at,
        status=OutingStatus(outing.status),
        passed=result.passed if result is not None else None,
        settings_version=result.settings_version if result is not None else None,
        evaluated_at=result.updated_at if evaluated and result is not None else None,
        log_received_at=log_received_at,
    )


def state_at(events: Iterable[GameEvent]) -> GameState:
    """The game state after `events` (oldest first): the last energy, the quest still open, the last mode."""
    energy: int | None = None
    open_quests: dict[int, None] = {}
    mode: str | None = None
    for event in events:
        if event.kind == GameEventKind.ENERGY_CHANGED and event.energy_after is not None:
            energy = event.energy_after
        elif event.kind == GameEventKind.QUEST_OPENED and event.quest_id is not None:
            open_quests[event.quest_id] = None
        elif event.kind in QUEST_CLOSED_KINDS and event.quest_id is not None:
            open_quests.pop(event.quest_id, None)
        elif event.kind == GameEventKind.MODE_CHANGED and event.detail:
            mode = event.detail.get("mode", mode)
        elif event.kind == GameEventKind.ONBOARDING_RESET:
            open_quests.clear()
    return GameState(comm_energy=energy, open_quest_id=next(reversed(open_quests), None), mode=mode)


async def metrics_timeline(
    db: AsyncSession,
    start: datetime,
    end: datetime,
    device_id: str | None = None,
    resolution: Resolution | None = None,
) -> TimelineRead:
    """The timeline of [start, end). Raises DeviceNotFoundError for an unknown `device_id`."""
    start, end = utc(start), utc(end)
    resolution = resolution or default_resolution(start, end)
    _, cfg = await active_settings(db)
    device = await the_device(db, device_id)
    player = await _the_player(db, device)

    sensors: list[SensorSlot] = []
    scores: list[OutdoorScoreSlot] = []
    runs: list[TimelineRun] = []
    outings: list[Outing] = []
    log_received: dict[int, datetime] = {}
    if device is not None:
        minutes = (
            await db.scalars(
                select(SensorMinute)
                .where(
                    SensorMinute.device_pk == device.id,
                    SensorMinute.minute >= start,
                    SensorMinute.minute < end,
                )
                .order_by(SensorMinute.minute)
            )
        ).all()
        telemetry = (
            await db.scalars(
                select(Telemetry)
                .where(
                    Telemetry.device_pk == device.id,
                    Telemetry.received_at >= start,
                    Telemetry.received_at < end,
                )
                .order_by(Telemetry.received_at)
            )
        ).all()
        sensors, scores = aggregate(minutes, telemetry, resolution)
        outings = list(
            (
                await db.scalars(
                    select(Outing)
                    .options(selectinload(Outing.result), selectinload(Outing.quest))
                    .where(Outing.device_pk == device.id, Outing.started_at < end)
                    .where((Outing.ended_at.is_(None)) | (Outing.ended_at >= start))
                    .order_by(Outing.started_at, Outing.id)
                )
            ).all()
        )
        runs = await run_stretches(db, device, start, end, outings, cfg)
        log_received = await _log_received(db, outings)

    state = GameState(comm_energy=None, open_quest_id=None, mode=None)
    events: list[GameEvent] = []
    upcoming: list[UpcomingQuest] = []
    if player is not None:
        before = (
            await db.scalars(
                select(GameEvent)
                .where(GameEvent.player_id == player.id, GameEvent.occurred_at < start)
                .order_by(GameEvent.occurred_at, GameEvent.id)
            )
        ).all()
        state = state_at(before)
        events = list(
            (
                await db.scalars(
                    select(GameEvent)
                    .where(GameEvent.player_id == player.id, GameEvent.occurred_at >= start)
                    .where(GameEvent.occurred_at < end)
                    .order_by(GameEvent.occurred_at, GameEvent.id)
                )
            ).all()
        )
        upcoming = upcoming_quests(await _open_quest(db, player.id), cfg)

    return TimelineRead(
        from_=start,
        to=end,
        resolution=resolution,
        device_id=device.device_id if device else None,
        sensors=sensors,
        derived=TimelineDerived(
            outdoor_score=scores,
            runs=runs,
            outings=[_timeline_outing(outing, log_received.get(outing.id)) for outing in outings],
        ),
        game=TimelineGame(state_at_from=state, events=[build_game_event_read(event) for event in events]),
        upcoming=upcoming,
    )
