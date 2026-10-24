"""The IoT part of the app as one object: broker connection, live hub and housekeeping.

Started and stopped in the lifespan of app/main.py; endpoints get it through `get_iot` (replaceable in tests).
"""

import asyncio
import contextlib
import logging

from app.core.config import settings
from app.db.session import async_session_maker
from app.iot.broker import Broker
from app.iot.handlers import handle_device_message, prune_telemetry
from app.iot.hub import Hub

logger = logging.getLogger(__name__)

PRUNE_INTERVAL_S = 3600


class IotService:
    def __init__(self) -> None:
        self.hub = Hub()
        self.broker = Broker(settings, self._on_message)
        self._tasks: list[asyncio.Task[None]] = []

    async def start(self) -> None:
        self._tasks = [
            asyncio.create_task(self.broker.run(), name="mqtt-broker"),
            asyncio.create_task(self._prune_loop(), name="telemetry-prune"),
        ]

    async def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
        for task in self._tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._tasks = []

    async def _on_message(self, topic: str, payload: bytes) -> None:
        async with async_session_maker() as session:
            await handle_device_message(session, self.hub, topic, payload)

    async def _prune_loop(self) -> None:
        while True:
            try:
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
            await asyncio.sleep(PRUNE_INTERVAL_S)


iot_service = IotService()


def get_iot() -> IotService:
    return iot_service
