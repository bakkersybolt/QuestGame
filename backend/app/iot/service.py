"""The IoT part of the app as one object: broker connection, live hub and housekeeping.

Started and stopped in the lifespan of app/main.py; endpoints get it through `get_iot` (replaceable in tests).
"""

import asyncio
import contextlib
import logging
from collections.abc import Iterable
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import async_session_maker
from app.iot import contract, dynsec
from app.iot.broker import Broker, BrokerUnavailable, DynsecError
from app.iot.handlers import handle_device_message, prune_telemetry
from app.iot.hub import Hub
from app.iot.journal import Direction, MessageJournal
from app.models.device import Device
from app.services.compass import resolve_compass_message
from app.services.log_sync import IDLE_CHECK_INTERVAL_S, close_idle_outings, prune_log_chunks

logger = logging.getLogger(__name__)

PRUNE_INTERVAL_S = 3600


class DynsecClient(Protocol):
    async def dynsec(
        self, commands: dynsec.Commands, ignore_errors: bool = False
    ) -> list[dict[str, Any]]: ...


class Publisher(Protocol):
    async def publish(
        self, topic: str, payload: dict[str, Any], qos: int = 1, retain: bool = False
    ) -> None: ...


async def publish_mode(broker: Publisher, device: Device) -> bool:
    """Publishes `devices.mode` retained on `devices/<id>/mode`, so the device gets it after every connect.

    Call it after every change of `device.mode` (after the commit). The database is the source of truth:
    without a broker this logs a warning and returns False; the next connect publishes every mode again
    (`publish_all_modes`).
    """
    message = contract.Mode.model_validate({"v": contract.VERSION, "mode": device.mode})
    try:
        await broker.publish(
            contract.topic(device.device_id, contract.KIND_MODE),
            message.model_dump(),
            qos=contract.MODE_QOS,
            retain=contract.MODE_RETAIN,
        )
    except BrokerUnavailable as error:
        logger.warning("Mode van '%s' niet gepubliceerd: %s", device.device_id, error)
        return False
    return True


async def publish_all_modes(session: AsyncSession, broker: Publisher) -> int:
    """Publishes the mode of every device again (after each connect); returns how many went out."""
    devices = (await session.scalars(select(Device).order_by(Device.device_id))).all()
    published = 0
    for device in devices:
        if not await publish_mode(broker, device):
            break
        published += 1
    return published


async def publish_compass(broker: Publisher, session: AsyncSession, device: Device) -> bool:
    """Publishes the compass of the device retained on `devices/<id>/compass` (`resolve_compass_message`).

    Call it after every change that moves the target (after the commit): compass_mode, a test quest given or
    stopped, the place of the open quest moved or deleted, linking, unlinking and reset (then `off`). Without
    a broker this logs a warning and returns False; the next connect publishes every compass again.
    """
    message = await resolve_compass_message(session, device)
    try:
        await broker.publish(
            contract.topic(device.device_id, contract.KIND_COMPASS),
            message,
            qos=contract.COMPASS_QOS,
            retain=contract.COMPASS_RETAIN,
        )
    except BrokerUnavailable as error:
        logger.warning("Kompas van '%s' niet gepubliceerd: %s", device.device_id, error)
        return False
    return True


async def publish_compasses(broker: Publisher, session: AsyncSession, devices: Iterable[Device]) -> None:
    """`publish_compass` for each device; stops at the first failure (the broker is gone)."""
    for device in devices:
        if not await publish_compass(broker, session, device):
            return


async def publish_all_compass(session: AsyncSession, broker: Publisher) -> int:
    """Publishes the compass of every device again (after each connect); returns how many went out."""
    devices = (await session.scalars(select(Device).order_by(Device.device_id))).all()
    published = 0
    for device in devices:
        if not await publish_compass(broker, session, device):
            break
        published += 1
    return published


async def sync_backend_role(broker: DynsecClient) -> None:
    """Gives the backend role the ACLs of the current contract (e.g. publishing `mode`); safe to repeat."""
    try:
        await broker.dynsec(dynsec.backend_role(), ignore_errors=True)
    except (BrokerUnavailable, DynsecError) as error:
        logger.warning("Rechten van de backend niet bijgewerkt: %s", error)


async def sync_device_roles(session: AsyncSession, broker: DynsecClient) -> int:
    """Gives the role of every existing device the ACLs of the current contract (e.g. the new kind `live`).

    Safe to repeat: an ACL that already exists is no error. Returns the number of devices brought up to date;
    a device whose role the broker refuses is logged and skipped, without the broker nothing happens.
    """
    device_ids = (await session.scalars(select(Device.device_id).order_by(Device.device_id))).all()
    synced = 0
    for device_id in device_ids:
        try:
            await broker.dynsec(dynsec.device_acls(device_id), ignore_errors=True)
        except BrokerUnavailable as error:
            logger.warning("Rechten van apparaten niet bijgewerkt: %s", error)
            break
        except DynsecError as error:
            logger.warning("Rechten van apparaat '%s' niet bijgewerkt: %s", device_id, error)
            continue
        synced += 1
    return synced


async def record_message(
    journal: MessageJournal, hub: Hub, direction: Direction, topic: str, payload: bytes
) -> None:
    """Keeps the raw message in the journal and passes it on live as a `raw` event (Debug tab)."""
    entry = journal.record(direction, topic, payload)
    await hub.publish({"type": "raw", **entry.model_dump(mode="json")})


class IotService:
    def __init__(self) -> None:
        self.hub = Hub()
        self.journal = MessageJournal()
        self.broker = Broker(settings, self._on_message, self._on_connected, self._on_sent)
        self._tasks: list[asyncio.Task[None]] = []

    async def start(self) -> None:
        self._tasks = [
            asyncio.create_task(self.broker.run(), name="mqtt-broker"),
            asyncio.create_task(self._prune_loop(), name="telemetry-prune"),
            asyncio.create_task(self._idle_outings_loop(), name="idle-outings"),
        ]

    async def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
        for task in self._tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._tasks = []

    async def _on_message(self, topic: str, payload: bytes) -> None:
        await record_message(self.journal, self.hub, "in", topic, payload)
        async with async_session_maker() as session:
            await handle_device_message(session, self.hub, topic, payload, iot=self)

    async def _on_sent(self, topic: str, payload: bytes) -> None:
        await record_message(self.journal, self.hub, "out", topic, payload)

    async def _on_connected(self) -> None:
        await sync_backend_role(self.broker)
        async with async_session_maker() as session:
            synced = await sync_device_roles(session, self.broker)
            if synced:
                logger.info("Rechten van %s apparaten bijgewerkt naar het contract", synced)
            published = await publish_all_modes(session, self.broker)
            compasses = await publish_all_compass(session, self.broker)
        if published:
            logger.info("Mode van %s apparaten opnieuw gepubliceerd", published)
        if compasses:
            logger.info("Kompas van %s apparaten opnieuw gepubliceerd", compasses)

    async def _prune_loop(self) -> None:
        while True:
            try:
                if settings.TELEMETRY_KEEP_DAYS <= 0:
                    removed = 0  # 0 = keep everything (sprint 6b, no time limit)
                else:
                    async with async_session_maker() as session:
                        removed = await prune_telemetry(session, settings.TELEMETRY_KEEP_DAYS)
                if removed:
                    logger.info(
                        "%s oude metingen verwijderd (ouder dan %s dagen)",
                        removed,
                        settings.TELEMETRY_KEEP_DAYS,
                    )
            except Exception:
                logger.exception("Opruimen van oude metingen mislukt")
            try:
                if settings.LOG_KEEP_DAYS <= 0:
                    removed = 0  # 0 = keep everything (sprint 6b, no time limit)
                else:
                    async with async_session_maker() as session:
                        removed = await prune_log_chunks(session, settings.LOG_KEEP_DAYS)
                if removed:
                    logger.info(
                        "%s oude logstukken verwijderd (ouder dan %s dagen)", removed, settings.LOG_KEEP_DAYS
                    )
            except Exception:
                logger.exception("Opruimen van oude logstukken mislukt")
            await asyncio.sleep(PRUNE_INTERVAL_S)

    async def _idle_outings_loop(self) -> None:
        """Closes receiving outings whose communicator stopped sending (log_sync.close_idle_outings)."""
        while True:
            await asyncio.sleep(IDLE_CHECK_INTERVAL_S)
            try:
                async with async_session_maker() as session:
                    await close_idle_outings(session, self)
            except Exception:
                logger.exception("Afsluiten van stille rondjes mislukt")


iot_service = IotService()


def get_iot() -> IotService:
    return iot_service
