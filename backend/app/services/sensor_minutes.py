"""Minute values per device for #12 (sprint 6b, plak 32): `sensor_minutes`.

A minute is always built again from the raw lines in `log_chunks` (of every session of the device), never by
adding a chunk to what is stored. That makes the result independent of duplicates and of the order in which
chunks arrive, and `rebuild` gives exactly what the chunk-by-chunk updates gave:

- `update_for_chunk` (called by `log_sync.store_chunk` for every new chunk, in the open transaction) refreshes
  the minutes the chunk touches; a minute that runs over two chunks is merged that way.
- `refresh_session` refreshes all minutes of a session (when it gets clock time later).
- `rebuild` refreshes every minute that has lines; `rescore` only `outdoor_score` (after new game settings).

Per minute: `activity` seconds `{s, w, r}`, `steps` (sum), `values` per `log_keys` key `{avg, min, max}` or
null when not measured (`wifi_rssi` null = "not visible" is not a number and does not count), `outdoor_score`
with the given game settings (mean of the signals in that minute; null without a signal in the minute, unlike
the outing measurement, which carries the previous score forward) and `weather` `{temp_c, humidity}` of the
hour when Open-Meteo knew it. Nothing commits here; the caller does.
"""

from collections.abc import Iterable
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.models.log import LogSession
from app.models.sensor_minute import SensorMinute
from app.services.game_settings_defs import GameSettingsValues, active_settings
from app.services.outdoor_score import Weather
from app.services.outings import (
    MINUTE_S,
    LogLines,
    build_minutes,
    chunk_start,
    epoch,
    from_epoch,
    load_lines,
    utc,
    weather_for_lines,
)

# The log keys that come from the signals (steps comes per second)
SIGNAL_KEYS = tuple(key for key in contract.LOG_KEYS if key != "steps")
VALUE_DECIMALS = 2
# rebuild/rescore go through the log in windows of this length (bounded memory)
WINDOW = timedelta(hours=6)


def _stats(numbers: list[float]) -> dict[str, float] | None:
    if not numbers:
        return None
    return {
        "avg": round(sum(numbers) / len(numbers), VALUE_DECIMALS),
        "min": min(numbers),
        "max": max(numbers),
    }


def summarise(
    lines: LogLines, weather: dict[datetime, Weather], cfg: GameSettingsValues
) -> dict[int, dict[str, Any]]:
    """Pure: per minute index (unix second // 60) the fields of a `sensor_minutes` row."""
    steps: dict[int, list[int]] = {}
    for second, (_, count) in lines.seconds.items():
        steps.setdefault(second // MINUTE_S, []).append(count)
    signals: dict[int, list[dict[str, Any]]] = {}
    for second, signal in lines.signals:
        signals.setdefault(second // MINUTE_S, []).append(signal)
    result: dict[int, dict[str, Any]] = {}
    for minute in build_minutes(lines, weather, cfg):
        own = signals.get(minute.index, [])
        values: dict[str, Any] = {"steps": _stats([float(n) for n in steps.get(minute.index, [])])}
        for key in SIGNAL_KEYS:
            values[key] = _stats([float(s[key]) for s in own if s.get(key) is not None])
        hour_weather = weather.get(from_epoch(minute.index * MINUTE_S).replace(minute=0))
        result[minute.index] = {
            "activity": dict(minute.counts),
            "steps": sum(steps.get(minute.index, [])),
            "values": values,
            # build_minutes carries the previous score into a minute without signals; here that is null
            "outdoor_score": minute.score if own else None,
            "weather": (
                {"temp_c": hour_weather.temp_c, "humidity": hour_weather.humidity} if hour_weather else None
            ),
        }
    return result


async def _device_lines(db: AsyncSession, device_pk: int, since: int, until: int) -> LogLines:
    """The lines of all sessions (with clock time) of the device in [since, until)."""
    sessions = (
        await db.scalars(
            select(LogSession)
            .where(LogSession.device_pk == device_pk, LogSession.boot_epoch.is_not(None))
            .order_by(LogSession.id)
        )
    ).all()
    merged = LogLines()
    for log_session in sessions:
        if log_session.started_at is not None and epoch(log_session.started_at) >= until:
            continue
        if log_session.last_line_at is not None and epoch(log_session.last_line_at) < since:
            continue
        lines = await load_lines(db, log_session, since=since, until=until)
        merged.seconds.update(lines.seconds)
        merged.signals.extend(lines.signals)
    merged.signals.sort(key=lambda item: item[0])
    return merged


async def _refresh(
    db: AsyncSession,
    device_pk: int,
    first_minute: int,
    last_minute: int,
    cfg: GameSettingsValues,
    *,
    only_score: bool = False,
) -> int:
    """Builds the minutes [first_minute, last_minute] of the device again and upserts them (no commit).
    Returns the number of minutes written."""
    since, until = first_minute * MINUTE_S, (last_minute + 1) * MINUTE_S
    lines = await _device_lines(db, device_pk, since, until)
    if not lines.seconds:
        return 0
    weather = await weather_for_lines(db, lines)
    built = summarise(lines, weather, cfg)
    existing = {
        epoch(row.minute) // MINUTE_S: row
        for row in (
            await db.scalars(
                select(SensorMinute).where(
                    SensorMinute.device_pk == device_pk,
                    SensorMinute.minute >= from_epoch(since),
                    SensorMinute.minute < from_epoch(until),
                )
            )
        ).all()
    }
    written = 0
    for index, fields in built.items():
        row = existing.get(index)
        if row is None:
            if only_score:
                continue
            db.add(SensorMinute(device_pk=device_pk, minute=from_epoch(index * MINUTE_S), **fields))
        elif only_score:
            row.outdoor_score = fields["outdoor_score"]
        else:
            for key, value in fields.items():
                setattr(row, key, value)
        written += 1
    await db.flush()
    return written


async def update_for_chunk(db: AsyncSession, device_pk: int, chunk: contract.LogChunk) -> None:
    """Summarises the lines of `chunk` per UTC minute and merges them into `sensor_minutes` (no commit)."""
    log_session = await db.scalar(
        select(LogSession).where(LogSession.device_pk == device_pk, LogSession.session_id == chunk.session_id)
    )
    if log_session is None or log_session.boot_epoch is None:
        return
    start = chunk_start(log_session.boot_epoch, chunk.start_ms)
    _, cfg = await active_settings(db)
    await _refresh(db, device_pk, start // MINUTE_S, (start + chunk.seconds - 1) // MINUTE_S, cfg)


async def _refresh_span(
    db: AsyncSession,
    device_pk: int,
    started: datetime,
    ended: datetime,
    cfg: GameSettingsValues,
    *,
    only_score: bool = False,
) -> int:
    count = 0
    first, last = epoch(started) // MINUTE_S, epoch(ended) // MINUTE_S
    step = int(WINDOW.total_seconds()) // MINUTE_S
    for window_first in range(first, last + 1, step):
        window_last = min(window_first + step - 1, last)
        count += await _refresh(db, device_pk, window_first, window_last, cfg, only_score=only_score)
    return count


async def refresh_session(db: AsyncSession, log_session: LogSession) -> int:
    """All minutes of one session again (it got clock time after earlier chunks); no commit."""
    if log_session.boot_epoch is None or log_session.started_at is None or log_session.last_line_at is None:
        return 0
    _, cfg = await active_settings(db)
    return await _refresh_span(
        db, log_session.device_pk, log_session.started_at, log_session.last_line_at, cfg
    )


async def _spans(db: AsyncSession, device_pk: int | None) -> Iterable[tuple[int, datetime, datetime]]:
    """Per device: the first and last line of its sessions with clock time."""
    query = (
        select(LogSession.device_pk, func.min(LogSession.started_at), func.max(LogSession.last_line_at))
        .where(LogSession.boot_epoch.is_not(None), LogSession.started_at.is_not(None))
        .group_by(LogSession.device_pk)
        .order_by(LogSession.device_pk)
    )
    if device_pk is not None:
        query = query.where(LogSession.device_pk == device_pk)
    rows = (await db.execute(query)).all()
    return [(pk, utc(first), utc(last)) for pk, first, last in rows if first is not None and last is not None]


async def rebuild(db: AsyncSession, device_pk: int | None, settings: GameSettingsValues) -> int:
    """Builds the minutes of one device (None = all) again from `log_chunks`; returns how many (no commit).
    Minutes whose chunks are gone (LOG_KEEP_DAYS) stay as they are."""
    count = 0
    for pk, started, ended in await _spans(db, device_pk):
        count += await _refresh_span(db, pk, started, ended, settings)
    return count


async def rescore(db: AsyncSession, settings: GameSettingsValues) -> int:
    """Calculates `outdoor_score` of all minutes again with `settings`; returns the number of minutes (no
    commit). Only minutes that still have their chunks can be rescored."""
    count = 0
    for pk, started, ended in await _spans(db, None):
        count += await _refresh_span(db, pk, started, ended, settings, only_score=True)
    return count
