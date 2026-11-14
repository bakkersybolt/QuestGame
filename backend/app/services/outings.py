"""Outings from the log (sprint 6): cutting outings from the log chunks of a session and measuring them.

The rules (docs/onderdelen/rondjes.md has them in Dutch):

- Every line of the log is one real second: `boot_epoch + start_ms // 1000 + i`. A minute is a whole UTC
  minute; its outdoor score is the mean of its signals (app/services/outdoor_score.py). A minute without
  signals takes the score of the minute before it.
- An outing starts at the first outdoor minute. Gaps of at most MAX_GAP_MINUTES indoor (or missing) minutes
  belong to it. It ends at its last outdoor minute and is closed as soon as more than MAX_GAP_MINUTES indoor
  minutes are followed by an outdoor minute (that one starts a new outing), after
  `outing_close_indoor_minutes` indoor minutes in a row, at a session change, or when no chunk came for
  `receiving_idle_minutes` (app/services/log_sync.py). These values are game settings (sprint 6b).
- An outing gets a row only once it has MIN_OUTDOOR_MINUTES outdoor minutes; a shorter one is never stored.
- While chunks come in, only the gap-free part of the session (seq without holes) counts, and the last minute
  only when it is complete: a closed outing never changes again. `final=True` (idle, session change) uses
  everything there is and closes every outing.

`close_outing` measures (`measure_outing`) and evaluates the outing for the first time (`evaluate_outing` in
app/services/evaluation.py, track B).
"""

import logging
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.iot.hub import Hub
from app.models.device import Device
from app.models.log import LogChunk, LogSession
from app.models.outing import Outing, OutingStatus
from app.models.play_area import PlayArea
from app.models.quest import Quest, QuestStatus
from app.schemas.outing import ActivityCounts, OutingMeasurement, OutingRunRead, TimelineMinute
from app.services import outdoor_score
from app.services.console_events import notify_console
from app.services.game_settings_defs import DEFAULT_SETTINGS, GameSettingsValues, active_settings
from app.services.outdoor_score import Weather
from app.services.weather import hour_of, weather_client

if TYPE_CHECKING:
    from app.iot.service import IotService

logger = logging.getLogger(__name__)

# The defaults; the values that count are game settings (sprint 6b, passed as `cfg`)
# Gaps of at most this many indoor minutes belong to the outing
MAX_GAP_MINUTES = DEFAULT_SETTINGS.max_gap_minutes
# An outing with fewer outdoor minutes is thrown away (never stored)
MIN_OUTDOOR_MINUTES = DEFAULT_SETTINGS.min_outdoor_minutes
# Runs and still stretches: gaps of at most this many other seconds belong to them
MAX_GAP_SECONDS = DEFAULT_SETTINGS.max_gap_seconds
MINUTE_S = 60
# While receiving without an open outing: look back this far before the newly gap-free chunks, so an outdoor
# minute that was waiting for a second one is seen again
LOOKBACK_S = 5 * MINUTE_S


def utc(moment: datetime) -> datetime:
    """SQLite gives naive datetimes back; they are UTC."""
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def epoch(moment: datetime) -> int:
    return int(utc(moment).timestamp())


def from_epoch(seconds: int) -> datetime:
    return datetime.fromtimestamp(seconds, UTC)


# --- From chunks to seconds and minutes (pure) --------------------------------------------------------------


@dataclass
class LogLines:
    """The log of (part of) one session per real second."""

    # unix second -> (activity code, steps)
    seconds: dict[int, tuple[str, int]] = field(default_factory=dict)
    # (unix second, raw signal as stored), sorted by time
    signals: list[tuple[int, dict[str, Any]]] = field(default_factory=list)


def chunk_start(boot_epoch: int, start_ms: int) -> int:
    return boot_epoch + start_ms // 1000


def lines_from_chunks(
    boot_epoch: int, payloads: Iterable[dict[str, Any]], since: int | None = None, until: int | None = None
) -> LogLines:
    """The seconds and signals of the chunks, only those in [since, until)."""
    lines = LogLines()

    def inside(second: int) -> bool:
        return (since is None or second >= since) and (until is None or second < until)

    for payload in payloads:
        start = chunk_start(boot_epoch, int(payload["start_ms"]))
        for i, (code, steps) in enumerate(zip(payload["activity"], payload["steps"], strict=False)):
            if inside(start + i):
                lines.seconds[start + i] = (code, int(steps))
        for signal in payload.get("signals", []):
            second = start + int(signal["t"])
            if inside(second):
                lines.signals.append((second, signal))
    lines.signals.sort(key=lambda item: item[0])
    return lines


@dataclass
class Minute:
    """One whole UTC minute with at least one line."""

    index: int  # unix second // 60
    first: int  # first line (unix second)
    last: int  # last line (unix second)
    seconds: int  # lines present
    counts: dict[str, int]
    score: float
    weather_used: bool
    # outdoor_threshold of the game settings the minute was built with
    threshold: float = DEFAULT_SETTINGS.outdoor_threshold

    @property
    def outdoor(self) -> bool:
        return self.score >= self.threshold


def build_minutes(
    lines: LogLines, weather: dict[datetime, Weather], cfg: GameSettingsValues = DEFAULT_SETTINGS
) -> list[Minute]:
    """The minutes of `lines` with their counts and outdoor score; `weather` per UTC hour (missing = none)."""
    per_minute: dict[int, list[int]] = {}
    for second in lines.seconds:
        per_minute.setdefault(second // MINUTE_S, []).append(second)
    signal_scores: dict[int, list[float]] = {}
    for second, signal in lines.signals:
        hour_weather = weather.get(hour_of(from_epoch(second)))
        signal_scores.setdefault(second // MINUTE_S, []).append(
            outdoor_score.signal_score(signal, hour_weather, cfg)
        )
    minutes: list[Minute] = []
    previous = 0.0
    for index in sorted(per_minute):
        seconds = per_minute[index]
        counts = {"s": 0, "w": 0, "r": 0}
        for second in seconds:
            code = lines.seconds[second][0]
            if code in counts:
                counts[code] += 1
        score = outdoor_score.minute_score(signal_scores.get(index, []))
        score = previous if score is None else score
        previous = score
        minutes.append(
            Minute(
                index=index,
                first=min(seconds),
                last=max(seconds),
                seconds=len(seconds),
                counts=counts,
                score=score,
                weather_used=hour_of(from_epoch(index * MINUTE_S)) in weather,
                threshold=cfg.outdoor_threshold,
            )
        )
    return minutes


@dataclass
class Group:
    """The minutes of one outing: from the first to the last outdoor minute, gaps included."""

    minutes: list[Minute]
    closed: bool = False

    @property
    def outdoor(self) -> list[Minute]:
        return [minute for minute in self.minutes if minute.outdoor]

    @property
    def started(self) -> int:
        return self.minutes[0].first

    @property
    def ended(self) -> int:
        return self.minutes[-1].last + 1


def cut_outings(
    minutes: Sequence[Minute], *, final: bool, close_after: int, cfg: GameSettingsValues = DEFAULT_SETTINGS
) -> list[Group]:
    """The outings in `minutes` (sorted). A group is closed when a later one started, when `close_after`
    minutes followed its last outdoor minute, or with `final`. Groups of any length: the caller drops the ones
    with fewer than `cfg.min_outdoor_minutes` outdoor minutes."""
    groups: list[Group] = []
    pending: list[Minute] = []  # indoor minutes after the last outdoor minute of the current group
    for minute in minutes:
        current = groups[-1] if groups and not groups[-1].closed else None
        if not minute.outdoor:
            if current is not None:
                pending.append(minute)
            continue
        if current is not None and minute.index - current.minutes[-1].index - 1 <= cfg.max_gap_minutes:
            current.minutes.extend(pending)
            current.minutes.append(minute)
        else:
            if current is not None:
                current.closed = True
            groups.append(Group([minute]))
        pending = []
    if groups and not groups[-1].closed:
        last_seen = minutes[-1].index
        groups[-1].closed = final or last_seen - groups[-1].minutes[-1].index >= close_after
    return groups


def stretches(activity: str, code: str, max_gap: int = MAX_GAP_SECONDS) -> list[tuple[int, int]]:
    """(start, duration) of the stretches of `code`, gaps of at most `max_gap` other seconds included."""
    found: list[tuple[int, int]] = []
    start = last = -1
    for i, char in enumerate(activity):
        if char != code:
            continue
        if start >= 0 and i - last - 1 <= max_gap:
            last = i
            continue
        if start >= 0:
            found.append((start, last - start + 1))
        start = last = i
    if start >= 0:
        found.append((start, last - start + 1))
    return found


def measure_lines(
    lines: LogLines,
    minutes: Sequence[Minute],
    started: int,
    ended: int,
    cfg: GameSettingsValues = DEFAULT_SETTINGS,
) -> OutingMeasurement:
    """The measurement of the outing [started, ended) from its lines and minutes."""
    span = "".join(lines.seconds.get(second, ("-", 0))[0] for second in range(started, ended))
    steps = sum(lines.seconds[second][1] for second in range(started, ended) if second in lines.seconds)
    distances = [
        int(signal["target_distance_m"])
        for second, signal in lines.signals
        if started <= second < ended and signal.get("target_distance_m") is not None
    ]
    first_minute = started // MINUTE_S
    inside = [minute for minute in minutes if started // MINUTE_S <= minute.index <= (ended - 1) // MINUTE_S]
    return OutingMeasurement(
        outdoor_seconds=sum(minute.seconds for minute in inside if minute.outdoor),
        steps=steps,
        runs=[
            OutingRunRead(start_s=s, duration_s=d)
            for s, d in stretches(span, contract.ACTIVITY_RUN, cfg.max_gap_seconds)
        ],
        min_target_distance_m=min(distances) if distances else None,
        longest_still_s=max(
            (d for _, d in stretches(span, contract.ACTIVITY_STILL, cfg.max_gap_seconds)), default=0
        ),
        timeline=[
            TimelineMinute(
                minute=minute.index - first_minute,
                activity=ActivityCounts(**minute.counts),
                outdoor_score=minute.score,
            )
            for minute in inside
        ],
        weather_used=bool(inside) and all(minute.weather_used for minute in inside),
    )


# --- Database ---------------------------------------------------------------------------------------------


async def load_lines(
    db: AsyncSession,
    log_session: LogSession,
    *,
    since: int | None = None,
    until: int | None = None,
    max_seq: int | None = None,
) -> LogLines:
    """The lines of a session (with boot_epoch) in [since, until), from chunks up to `max_seq`."""
    boot = log_session.boot_epoch
    if boot is None:
        return LogLines()
    query = select(LogChunk.payload).where(LogChunk.log_session_id == log_session.id)
    if since is not None:
        # A chunk is at most LOG_CHUNK_MAX_SECONDS long: one that starts earlier cannot reach `since`
        query = query.where(LogChunk.start_ms > (since - boot - contract.LOG_CHUNK_MAX_SECONDS) * 1000)
    if until is not None:
        query = query.where(LogChunk.start_ms < (until - boot + 1) * 1000)
    if max_seq is not None:
        query = query.where(LogChunk.seq <= max_seq)
    payloads = (await db.scalars(query.order_by(LogChunk.seq))).all()
    return lines_from_chunks(boot, payloads, since, until)


async def weather_for_lines(db: AsyncSession, lines: LogLines) -> dict[datetime, Weather]:
    """The weather per hour of the lines at the center of the play area; empty without a play area."""
    if not lines.seconds:
        return {}
    play_area = await db.scalar(select(PlayArea).order_by(PlayArea.id).limit(1))
    if play_area is None:
        return {}
    hours = {hour_of(from_epoch(second)) for second in (min(lines.seconds), max(lines.seconds))}
    hours |= {hour_of(from_epoch(second)) for second in range(min(lines.seconds), max(lines.seconds), 3600)}
    return await weather_client.hourly(play_area.center_lat, play_area.center_lon, hours)


async def measure_outing(
    db: AsyncSession, outing: Outing, cfg: GameSettingsValues | None = None
) -> OutingMeasurement:
    """Outdoor seconds, steps, runs, the smallest target distance, the longest still stretch and the timeline
    of one outing, from its log chunks and the weather (Open-Meteo), with `cfg` (default: the active game
    settings)."""
    log_session = await db.get(LogSession, outing.log_session_id) if outing.log_session_id else None
    started = epoch(outing.started_at)
    if outing.ended_at is not None:
        ended = epoch(outing.ended_at)
    elif log_session is not None and log_session.last_line_at is not None:
        ended = epoch(log_session.last_line_at) + 1
    else:
        ended = started
    if log_session is None or log_session.boot_epoch is None or ended <= started:
        return OutingMeasurement(
            outdoor_seconds=0,
            steps=0,
            runs=[],
            min_target_distance_m=None,
            longest_still_s=0,
            timeline=[],
            weather_used=False,
        )
    if cfg is None:
        _, cfg = await active_settings(db)
    lines = await load_lines(db, log_session, since=started, until=ended)
    minutes = build_minutes(lines, await weather_for_lines(db, lines), cfg)
    return measure_lines(lines, minutes, started, ended, cfg)


async def chunks_received(db: AsyncSession, outing: Outing) -> int:
    """The log chunks of the session that hold a second of the outing (until now while receiving)."""
    if outing.log_session_id is None:
        return 0
    log_session = await db.get(LogSession, outing.log_session_id)
    if log_session is None or log_session.boot_epoch is None:
        return 0
    boot = log_session.boot_epoch
    started = epoch(outing.started_at)
    end_moment = outing.ended_at or log_session.last_line_at
    ended = epoch(end_moment) + (0 if outing.ended_at else 1) if end_moment is not None else started + 1
    rows = (
        await db.execute(
            select(LogChunk.start_ms, LogChunk.payload).where(
                LogChunk.log_session_id == log_session.id,
                LogChunk.start_ms > (started - boot - contract.LOG_CHUNK_MAX_SECONDS) * 1000,
                LogChunk.start_ms < (ended - boot) * 1000,
            )
        )
    ).all()
    count = 0
    for start_ms, payload in rows:
        first = chunk_start(boot, start_ms)
        if first < ended and first + len(payload.get("activity", "")) > started:
            count += 1
    return count


async def outing_event(db: AsyncSession, outing: Outing) -> dict[str, Any]:
    """The live event on /devices/stream for #6 and #7."""
    device_id = await db.scalar(select(Device.device_id).where(Device.id == outing.device_pk))
    return {
        "type": "outing",
        "device_id": device_id,
        "outing_id": outing.id,
        "status": outing.status,
        "chunks_received": await chunks_received(db, outing),
    }


async def publish_outing_event(db: AsyncSession, hub: Hub, outing: Outing) -> None:
    try:
        await hub.publish(await outing_event(db, outing))
    except Exception:  # a live event must never break storing or evaluating
        logger.exception("Event van rondje %s niet verstuurd", outing.id)


async def _open_quest_id(db: AsyncSession, player_id: int | None) -> int | None:
    """The quest that is open now for the player of the device: the outing started just now or in the
    backlog of this sync, and an earlier outing of the same sync is evaluated before this one is made."""
    if player_id is None:
        return None
    return await db.scalar(
        select(Quest.id)
        .where(Quest.player_id == player_id, Quest.status == QuestStatus.OPEN)
        .order_by(Quest.created_at.desc(), Quest.id.desc())
        .limit(1)
    )


async def _player_of(db: AsyncSession, device_pk: int) -> int | None:
    return await db.scalar(select(Device.player_id).where(Device.id == device_pk))


async def close_outing(db: AsyncSession, iot: "IotService", outing: Outing) -> bool:
    """Sets the outing to `closed` (with its `ended_at` already set), then measures it and evaluates it for
    the first time (`evaluate_outing(first_time=True)`). A failing evaluation is logged and rolled back: the
    outing stays `closed` and POST /outings/{id}/evaluate can measure it again. Returns whether the
    evaluation worked. After a failure the objects of `db` are expired: get them again."""
    # Imported here: evaluation imports app.iot.service, which imports this module through the handlers
    from app.services import evaluation

    outing_id, device_pk = outing.id, outing.device_pk
    outing.status = OutingStatus.CLOSED
    await db.commit()
    await publish_outing_event(db, iot.hub, outing)
    player_id = await _player_of(db, device_pk)
    if player_id is not None:
        await notify_console(player_id)  # the end of "Log komt binnen" on #2
    try:
        measurement = await measure_outing(db, outing)
        await evaluation.evaluate_outing(db, iot, outing, measurement, first_time=True)
        await db.commit()
    except Exception:
        logger.exception("Beoordelen van rondje %s mislukt; het blijft closed", outing_id)
        await db.rollback()
        return False
    await db.refresh(outing)
    await publish_outing_event(db, iot.hub, outing)
    return True


async def _seqs(db: AsyncSession, log_session: LogSession) -> list[int]:
    return list(
        (
            await db.scalars(
                select(LogChunk.seq).where(LogChunk.log_session_id == log_session.id).order_by(LogChunk.seq)
            )
        ).all()
    )


def gap_free_end(seqs: Sequence[int]) -> int | None:
    """The last seq of the part without holes, from the lowest seq (sorted input)."""
    if not seqs:
        return None
    end = seqs[0]
    for seq in seqs[1:]:
        if seq != end + 1:
            break
        end = seq
    return end


async def update_outings(
    db: AsyncSession,
    iot: "IotService",
    device: Device,
    log_session: LogSession,
    *,
    final: bool = False,
    new_seq: int | None = None,
) -> list[Outing]:
    """Cuts the outings of a session again from its chunks: creates, grows and closes them. `new_seq` = the
    chunk that was just stored; `final` = no chunk will come any more (closes everything). Returns the
    outings that are still receiving."""
    boot = log_session.boot_epoch
    if boot is None:
        return []
    # Plain values: a failed evaluation rolls back and expires the objects of `db`
    device_pk, session_pk = device.id, log_session.id
    receiving_ids = list(
        (
            await db.scalars(
                select(Outing.id)
                .where(Outing.log_session_id == session_pk, Outing.status == OutingStatus.RECEIVING)
                .order_by(Outing.started_at, Outing.id)
            )
        ).all()
    )
    first_receiving = await db.get(Outing, receiving_ids[0]) if receiving_ids else None
    last_end = await db.scalar(
        select(Outing.ended_at)
        .where(Outing.log_session_id == session_pk, Outing.status != OutingStatus.RECEIVING)
        .order_by(Outing.ended_at.desc())
        .limit(1)
    )
    floor = epoch(last_end) if last_end is not None else None

    max_seq: int | None = None
    since = epoch(first_receiving.started_at) if first_receiving is not None else floor
    if not final:
        max_seq = gap_free_end(await _seqs(db, log_session))
        if max_seq is None or (new_seq is not None and new_seq > max_seq):
            return [o for o in [first_receiving] if o is not None]  # behind a hole: nothing new yet
        if first_receiving is None and new_seq is not None:
            start_ms = await db.scalar(
                select(LogChunk.start_ms).where(
                    LogChunk.log_session_id == session_pk, LogChunk.seq == new_seq
                )
            )
            since = chunk_start(boot, start_ms or 0) - LOOKBACK_S
            since = max(since, floor) if floor is not None else since

    _, cfg = await active_settings(db)
    lines = await load_lines(db, log_session, since=since, max_seq=max_seq)
    minutes = build_minutes(lines, await weather_for_lines(db, lines), cfg)
    if not final and minutes and minutes[-1].seconds < MINUTE_S:
        minutes = minutes[:-1]  # the last minute is not complete yet
    groups = [
        group
        for group in cut_outings(minutes, final=final, close_after=cfg.outing_close_indoor_minutes, cfg=cfg)
        if len(group.outdoor) >= cfg.min_outdoor_minutes
    ]

    still_receiving: list[int] = []
    for group in groups:
        outing = await db.get(Outing, receiving_ids.pop(0)) if receiving_ids else None
        if outing is None:
            player_id = await _player_of(db, device_pk)
            outing = Outing(
                device_pk=device_pk,
                log_session_id=session_pk,
                quest_id=await _open_quest_id(db, player_id),
                started_at=from_epoch(group.started),
                status=OutingStatus.RECEIVING,
            )
            db.add(outing)
            await db.commit()
            if player_id is not None:
                await notify_console(player_id)  # "Log komt binnen" on #2
        else:
            outing.started_at = from_epoch(group.started)
        if group.closed:
            outing.ended_at = from_epoch(group.ended)
            await close_outing(db, iot, outing)
        else:
            still_receiving.append(outing.id)
    for outing_id in receiving_ids:
        # The minutes of this outing are no longer outside (e.g. weather that came later): it is no outing
        logger.info("Rondje %s vervalt: geen buitenminuten meer", outing_id)
        stale = await db.get(Outing, outing_id)
        if stale is not None:
            await db.delete(stale)
    await db.commit()
    return [
        outing for outing_id in still_receiving if (outing := await db.get(Outing, outing_id)) is not None
    ]
