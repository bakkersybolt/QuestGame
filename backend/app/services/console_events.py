"""Live signals for the console: `notify_console(player_id)` tells the open /console/stream connections of
that player to fetch GET /console again (`{"type": "console"}`).

Every open stream registers a queue here (`console_listener`). The signal carries no data: GET /console stays
the one source of truth. A full queue already holds a signal, so a missed one changes nothing.

Device events (online/offline, telemetry) of the linked communicator reach the stream through the IoT hub:
`is_console_device_event` picks them out, the stream endpoint looks up whether the device is linked to its
player.
"""

import asyncio
import logging
from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, suppress
from typing import Any

from app.iot import contract

logger = logging.getLogger(__name__)

CONSOLE_EVENT: dict[str, str] = {"type": "console"}

# Hub events of a device that change the console: online/offline (status) and new telemetry (battery,
# movement, last contact)
CONSOLE_DEVICE_KINDS = frozenset({contract.KIND_STATUS, contract.KIND_TELEMETRY})

# One pending signal is enough: the frontend fetches everything again anyway
_QUEUE_SIZE = 1

_listeners: dict[int, set[asyncio.Queue[dict[str, str]]]] = defaultdict(set)


@asynccontextmanager
async def console_listener(player_id: int) -> AsyncIterator["asyncio.Queue[dict[str, str]]"]:
    """A queue that receives `CONSOLE_EVENT` for this player while the context is open."""
    queue: asyncio.Queue[dict[str, str]] = asyncio.Queue(_QUEUE_SIZE)
    _listeners[player_id].add(queue)
    try:
        yield queue
    finally:
        queues = _listeners.get(player_id)
        if queues is not None:
            queues.discard(queue)
            if not queues:
                _listeners.pop(player_id, None)


def signal_queue(queue: "asyncio.Queue[dict[str, str]]") -> None:
    """Put one signal in the queue; a full queue already has one waiting."""
    with suppress(asyncio.QueueFull):
        queue.put_nowait(CONSOLE_EVENT)


async def notify_console(player_id: int) -> None:
    """Sends `{"type": "console"}` to every open /console/stream connection of this player. Never raises."""
    try:
        for queue in list(_listeners.get(player_id, ())):
            signal_queue(queue)
    except Exception:  # a signal must never break the caller (linking, reset)
        logger.exception("Seintje naar het controlescherm mislukt")


def listener_count(player_id: int) -> int:
    """How many streams of this player are open (for tests and logs)."""
    return len(_listeners.get(player_id, ()))


def is_console_device_event(event: dict[str, Any]) -> bool:
    """A hub event that may change the console of the player the device is linked to."""
    return event.get("type") in CONSOLE_DEVICE_KINDS and isinstance(event.get("device_id"), str)
