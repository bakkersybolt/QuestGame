"""Processing of messages from devices: store what matters and pass a live event to the frontend."""

import json
import logging
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from pydantic import ValidationError
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.iot.hub import Hub
from app.models.device import Command, Device, Telemetry
from app.services.log_sync import handle_log_chunk

if TYPE_CHECKING:
    from app.iot.service import IotService

logger = logging.getLogger(__name__)


def utcnow() -> datetime:
    return datetime.now(UTC)


async def handle_device_message(
    session: AsyncSession, hub: Hub, topic: str, payload: bytes, iot: "IotService | None" = None
) -> None:
    """Validates a device message and stores what matters. `iot` (broker and hub) is needed for log chunks:
    they are acknowledged over the broker and may close and evaluate an outing (app/services/log_sync.py)."""
    parsed = contract.parse_topic(topic)
    if parsed is None:
        return
    device_id, kind = parsed
    model = contract.DEVICE_MESSAGES.get(kind)
    if model is None:
        return

    try:
        message = model.model_validate_json(payload)
    except ValidationError as error:
        logger.warning("Ongeldig %s-bericht van '%s': %s", kind, device_id, error.errors()[0]["msg"])
        return

    now = utcnow()
    event: dict = {"type": kind, "device_id": device_id, "at": now.isoformat()}

    if isinstance(message, contract.Live):
        # Live data is never stored and needs no database at all (up to 10 messages per second). The broker
        # lets only a known device publish on its own topics, so the device lookup is not needed either.
        await hub.publish(event | {"uptime_ms": message.uptime_ms, "data": message.data})
        return
    if isinstance(message, contract.Diag):
        # Diagnosis of one part (Debug tab): like live, passed on without any database work
        await hub.publish(
            event | {"component": message.component, "uptime_ms": message.uptime_ms, "data": message.data}
        )
        return

    device = await session.scalar(select(Device).where(Device.device_id == device_id))
    if device is None:
        logger.warning("Bericht van onbekend apparaat '%s' op %s genegeerd", device_id, topic)
        return

    if isinstance(message, contract.Telemetry):
        session.add(Telemetry(device=device, received_at=now, uptime_ms=message.uptime_ms, data=message.data))
        device.online = True
        device.last_seen_at = now
        event |= {"uptime_ms": message.uptime_ms, "data": message.data}
    elif isinstance(message, contract.Status):
        device.online = message.state == contract.STATE_ONLINE
        if device.online:
            device.last_seen_at = now
        event |= {"state": message.state}
    elif isinstance(message, contract.Info):
        # Every info message describes the device as it is now: a field it leaves out becomes None
        device.firmware = message.firmware
        device.board = message.board
        device.ip = message.ip
        device.reset_reason = message.reset_reason
        event |= {
            "firmware": message.firmware,
            "board": message.board,
            "ip": message.ip,
            "reset_reason": message.reset_reason,
        }
    elif isinstance(message, contract.Components):
        # Every components message describes all parts as they are now: it replaces the previous one
        components = {key: item.model_dump(exclude_none=True) for key, item in message.components.items()}
        device.components = components
        device.components_at = now
        event |= {"components": components}
    elif isinstance(message, contract.Log):
        # Logs are not stored: they are for watching live (frontend, `appcreator dev`)
        event |= {"level": message.level, "msg": message.msg, "component": message.component}
    elif isinstance(message, contract.LogChunk):
        if iot is None:
            logger.warning("Logstuk van '%s' genegeerd: geen broker om het te bevestigen", device_id)
            return
        # The raw JSON, not a dump of the model: `wifi_rssi: null` and a left-out `wifi_rssi` differ
        await handle_log_chunk(session, iot, device, message, json.loads(payload), now)
        return
    elif isinstance(message, contract.Ack):
        command = await session.get(Command, message.id)
        if command is None or command.device_pk != device.id:
            logger.warning("Ack van '%s' voor onbekend commando %s", device_id, message.id)
            return
        command.status = "acked" if message.ok else "failed"
        command.error = message.error
        command.acked_at = now
        event |= {"command_id": command.id, "name": command.name, "ok": message.ok, "error": message.error}

    await session.commit()
    await hub.publish(event)


async def prune_telemetry(session: AsyncSession, keep_days: int) -> int:
    """Removes measurements older than keep_days; returns the number of removed rows. 0 = never remove."""
    if keep_days <= 0:
        return 0
    cutoff = utcnow() - timedelta(days=keep_days)
    result = await session.execute(delete(Telemetry).where(Telemetry.received_at < cutoff))
    await session.commit()
    return result.rowcount or 0
