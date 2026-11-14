"""Receiving the continuous log (sprint 6): store a chunk, acknowledge it, and keep the outings up to date.

Per incoming `log_chunk` (`handle_log_chunk`, called by app/iot/handlers.py):

1. `store_chunk`: find or make the session (device, session_id), recognise a duplicate (same seq), set or fill
   in `boot_epoch`, store the raw payload and update `started_at`/`last_line_at` of the session. Commit.
2. `publish_chunk_ack` on `log_chunk_ack`, also for a duplicate: only then may the device delete the chunk.
3. A hub event `{"type": "log_chunk", ...}` for the device pages.
4. Not for a duplicate or a session without clock time: a session change closes the outings of older sessions
   of the device, then `update_outings` (app/services/outings.py) grows, makes or closes the outings of this
   session, and every outing that is still receiving gets a hub event `{"type": "outing", ...}`.

`close_idle_outings` (every minute from app/iot/service.py) closes what is left when no chunk came for
`receiving_idle_minutes` (a game setting). `prune_log_chunks` removes chunks after LOG_KEEP_DAYS (0 = never;
sessions and outings stay). `store_chunk` also updates the minute values (app/services/sensor_minutes.py).
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.iot.broker import BrokerUnavailable
from app.models.device import Device
from app.models.log import LogChunk, LogSession
from app.models.outing import Outing, OutingStatus
from app.services import sensor_minutes
from app.services.game_settings_defs import DEFAULT_SETTINGS, active_settings
from app.services.outings import (
    chunk_start,
    chunks_received,
    from_epoch,
    publish_outing_event,
    update_outings,
    utc,
)

if TYPE_CHECKING:
    from app.iot.service import IotService, Publisher

logger = logging.getLogger(__name__)

# A receiving outing whose session got no chunk for this long is closed with what there is (the communicator
# was switched off, or went outside again before 5 indoor minutes were sent)
RECEIVING_IDLE_MINUTES = DEFAULT_SETTINGS.receiving_idle_minutes  # the default of the game setting
# How often app/iot/service.py calls close_idle_outings
IDLE_CHECK_INTERVAL_S = 60
# A session that went quiet is looked at once more in this window after RECEIVING_IDLE_MINUTES, for outdoor
# minutes that were behind a hole while receiving
IDLE_WINDOW = timedelta(seconds=2 * IDLE_CHECK_INTERVAL_S)


def utcnow() -> datetime:
    return datetime.now(UTC)


@dataclass
class StoredChunk:
    log_session: LogSession
    duplicate: bool
    new_session: bool


async def _update_session_times(db: AsyncSession, log_session: LogSession) -> None:
    """`started_at` (first line) and `last_line_at` (last line) from the stored chunks."""
    boot = log_session.boot_epoch
    if boot is None:
        return
    first_ms = await db.scalar(
        select(func.min(LogChunk.start_ms)).where(LogChunk.log_session_id == log_session.id)
    )
    last = (
        await db.execute(
            select(LogChunk.start_ms, LogChunk.payload)
            .where(LogChunk.log_session_id == log_session.id)
            .order_by(LogChunk.start_ms.desc())
            .limit(1)
        )
    ).first()
    if first_ms is None or last is None:
        return
    log_session.started_at = from_epoch(chunk_start(boot, first_ms))
    log_session.last_line_at = from_epoch(
        chunk_start(boot, last.start_ms) + len(last.payload["activity"]) - 1
    )


async def store_chunk(
    db: AsyncSession, device: Device, chunk: contract.LogChunk, raw: dict[str, Any], now: datetime
) -> StoredChunk:
    """Stores one chunk (the raw payload, not a dump of `chunk`) and commits. A duplicate (same device,
    session_id and seq) is not stored again."""
    log_session = await db.scalar(
        select(LogSession).where(LogSession.device_pk == device.id, LogSession.session_id == chunk.session_id)
    )
    new_session = log_session is None
    got_clock = False
    if log_session is None:
        log_session = LogSession(
            device_pk=device.id, session_id=chunk.session_id, boot_epoch=chunk.boot_epoch
        )
        db.add(log_session)
        await db.flush()
    elif log_session.boot_epoch is None and chunk.boot_epoch is not None:
        # The session got clock time later: all its chunks (also the earlier ones) now have a real time
        log_session.boot_epoch = chunk.boot_epoch
        got_clock = True
    elif chunk.boot_epoch is not None and log_session.boot_epoch != chunk.boot_epoch:
        logger.debug(
            "boot_epoch van sessie %s wijkt af (%s, eerder %s); de eerste blijft",
            chunk.session_id,
            chunk.boot_epoch,
            log_session.boot_epoch,
        )

    duplicate = (
        await db.scalar(
            select(LogChunk.id).where(LogChunk.log_session_id == log_session.id, LogChunk.seq == chunk.seq)
        )
        is not None
    )
    if not duplicate:
        db.add(
            LogChunk(
                log_session_id=log_session.id,
                seq=chunk.seq,
                start_ms=chunk.start_ms,
                payload=raw,
                received_at=now,
            )
        )
        await db.flush()
        await _update_session_times(db, log_session)
        if got_clock:
            # The earlier chunks of the session now have a real time too
            await sensor_minutes.refresh_session(db, log_session)
        else:
            await sensor_minutes.update_for_chunk(db, device.id, chunk)
    await db.commit()
    return StoredChunk(log_session=log_session, duplicate=duplicate, new_session=new_session)


async def publish_chunk_ack(broker: "Publisher", device_id: str, session_id: str, seq: int) -> bool:
    """Publishes `log_chunk_ack` (QoS 1, not retained). Without a broker: a warning and False; the device
    sends the chunk again after LOG_CHUNK_RESEND_AFTER_S and gets its ack then."""
    message = contract.LogChunkAck(v=contract.VERSION, session_id=session_id, seq=seq)
    try:
        await broker.publish(
            contract.topic(device_id, contract.KIND_LOG_CHUNK_ACK),
            message.model_dump(),
            qos=contract.LOG_CHUNK_ACK_QOS,
            retain=contract.LOG_CHUNK_ACK_RETAIN,
        )
    except BrokerUnavailable as error:
        logger.warning("Bevestiging van logstuk %s/%s niet verstuurd: %s", session_id, seq, error)
        return False
    return True


async def _close_older_sessions(db: AsyncSession, iot: "IotService", device: Device, boot_epoch: int) -> None:
    """A session change: the outings that still receive in older sessions of this device are closed."""
    older = (
        await db.scalars(
            select(LogSession)
            .join(Outing, Outing.log_session_id == LogSession.id)
            .where(
                LogSession.device_pk == device.id,
                LogSession.boot_epoch < boot_epoch,
                Outing.status == OutingStatus.RECEIVING,
            )
            .distinct()
        )
    ).all()
    for log_session in older:
        await update_outings(db, iot, device, log_session, final=True)


async def handle_log_chunk(
    db: AsyncSession,
    iot: "IotService",
    device: Device,
    chunk: contract.LogChunk,
    raw: dict[str, Any],
    now: datetime | None = None,
) -> None:
    """Everything that happens when a valid log chunk arrives (see the module docstring)."""
    now = now or utcnow()
    device_pk, device_id = device.id, device.device_id
    stored = await store_chunk(db, device, chunk, raw, now)
    await publish_chunk_ack(iot.broker, device_id, chunk.session_id, chunk.seq)
    await iot.hub.publish(
        {
            "type": contract.KIND_LOG_CHUNK,
            "device_id": device_id,
            "at": now.isoformat(),
            "session_id": chunk.session_id,
            "seq": chunk.seq,
            "seconds": chunk.seconds,
            "duplicate": stored.duplicate,
        }
    )
    boot = stored.log_session.boot_epoch
    if stored.duplicate or boot is None:
        return
    session_pk = stored.log_session.id
    try:
        if stored.new_session:
            await _close_older_sessions(db, iot, device, boot)
        device = await db.get(Device, device_pk) or device
        log_session = await db.get(LogSession, session_pk)
        if log_session is None:
            return
        receiving = await update_outings(db, iot, device, log_session, new_seq=chunk.seq)
    except Exception:
        logger.exception(
            "Rondjes van '%s' niet bijgewerkt na logstuk %s/%s", device_id, chunk.session_id, chunk.seq
        )
        await db.rollback()
        return
    for outing in receiving:
        await publish_outing_event(db, iot.hub, outing)


async def close_idle_outings(db: AsyncSession, iot: "IotService", now: datetime | None = None) -> int:
    """Closes the outings of sessions that got no chunk for `receiving_idle_minutes`, with everything there is
    (`update_outings(final=True)`). Also looks once more at a session that just went quiet without a receiving
    outing. Returns the number of sessions it went through."""
    now = now or utcnow()
    _, cfg = await active_settings(db)
    idle_since = now - timedelta(minutes=cfg.receiving_idle_minutes)
    last_chunk = (
        select(LogChunk.log_session_id, func.max(LogChunk.received_at).label("last_at"))
        .group_by(LogChunk.log_session_id)
        .subquery()
    )
    receiving = select(Outing.log_session_id).where(Outing.status == OutingStatus.RECEIVING)
    rows = (
        await db.execute(
            select(LogSession.id, LogSession.device_pk, last_chunk.c.last_at)
            .join(last_chunk, last_chunk.c.log_session_id == LogSession.id)
            .where(LogSession.boot_epoch.is_not(None), last_chunk.c.last_at < idle_since)
            .where(LogSession.id.in_(receiving) | (last_chunk.c.last_at >= idle_since - IDLE_WINDOW))
        )
    ).all()
    handled = 0
    for session_pk, device_pk, _ in rows:
        try:
            device = await db.get(Device, device_pk)
            log_session = await db.get(LogSession, session_pk)
            if device is None or log_session is None:
                continue
            await update_outings(db, iot, device, log_session, final=True)
        except Exception:
            logger.exception("Rondjes van logsessie %s niet afgesloten", session_pk)
            await db.rollback()
            continue
        handled += 1
    return handled


@dataclass
class SyncState:
    """What #2 needs for "Log komt binnen" (ConsoleRead.sync, built by track B in app/services/console.py)."""

    receiving: bool  # an outing of the device is receiving
    chunks_received: int  # chunks received so far in the receiving outings
    last_chunk_at: datetime | None  # when the last chunk of the device came in


async def sync_state(db: AsyncSession, device_pk: int) -> SyncState:
    outings = (
        await db.scalars(
            select(Outing).where(Outing.device_pk == device_pk, Outing.status == OutingStatus.RECEIVING)
        )
    ).all()
    last_at = await db.scalar(
        select(func.max(LogChunk.received_at))
        .join(LogSession, LogSession.id == LogChunk.log_session_id)
        .where(LogSession.device_pk == device_pk)
    )
    return SyncState(
        receiving=bool(outings),
        chunks_received=sum([await chunks_received(db, outing) for outing in outings]),
        last_chunk_at=utc(last_at) if last_at is not None else None,
    )


async def prune_log_chunks(db: AsyncSession, keep_days: int, now: datetime | None = None) -> int:
    """Removes log chunks received more than keep_days ago; sessions and outings stay. Returns the count.
    keep_days 0 (the default since sprint 6b) = never remove anything."""
    if keep_days <= 0:
        return 0
    cutoff = (now or utcnow()) - timedelta(days=keep_days)
    result = await db.execute(delete(LogChunk).where(LogChunk.received_at < cutoff))
    await db.commit()
    return result.rowcount or 0
