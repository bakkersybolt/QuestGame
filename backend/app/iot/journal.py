"""Message journal for debugging: the last raw MQTT messages per device, in both directions.

Kept in memory only (lost on a restart): it is for watching what goes to and from a controller,
including messages the contract rejects. Shown on the Debug tab of the device page.
"""

import itertools
import json
from collections import deque
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from app.iot import contract

Direction = Literal["in", "out"]

MAX_ENTRIES = 2000  # per device
MAX_DEVICES = 50  # the oldest device bucket is dropped beyond this
MAX_RAW_CHARS = 4096  # longer payloads are cut off in `raw` (size keeps the real length)
OTHER_DEVICE = "_other"  # bucket for topics that do not name a device


class JournalEntry(BaseModel):
    seq: int
    at: datetime
    device_id: str
    direction: Direction
    topic: str
    kind: str | None
    size: int
    raw: str
    parsed: Any = None  # the decoded JSON, also when the contract rejects it; None if it is no JSON
    valid: bool
    error: str | None = None


def _model_for(direction: Direction, kind: str) -> type[BaseModel] | None:
    if direction == "out":
        return contract.Command if kind == contract.KIND_CMD else None
    return contract.DEVICE_MESSAGES.get(kind)


def _first_error(error: ValidationError) -> str:
    first = error.errors(include_url=False)[0]
    location = ".".join(str(part) for part in first["loc"])
    return f"{location}: {first['msg']}" if location else first["msg"]


def inspect(
    direction: Direction, topic: str, payload: bytes
) -> tuple[str, str | None, Any, bool, str | None]:
    """(device_id, kind, parsed, valid, error) of one message, checked against the contract."""
    parts = contract.parse_topic(topic)
    if parts is None:
        return OTHER_DEVICE, None, None, False, "topic past niet in het contract (devices/<id>/<soort>)"
    device_id, kind = parts

    try:
        parsed = json.loads(payload)
    except ValueError:
        parsed = None

    model = _model_for(direction, kind)
    if model is None:
        return device_id, kind, parsed, False, f"onbekende soort '{kind}' voor richting {direction}"
    try:
        model.model_validate_json(payload)
    except ValidationError as error:
        return device_id, kind, parsed, False, _first_error(error)
    return device_id, kind, parsed, True, None


class MessageJournal:
    def __init__(self, max_entries: int = MAX_ENTRIES, max_devices: int = MAX_DEVICES) -> None:
        self._max_entries = max_entries
        self._max_devices = max_devices
        self._buckets: dict[str, deque[JournalEntry]] = {}
        self._seq = itertools.count(1)

    def record(self, direction: Direction, topic: str, payload: bytes) -> JournalEntry:
        device_id, kind, parsed, valid, error = inspect(direction, topic, payload)
        entry = JournalEntry(
            seq=next(self._seq),
            at=datetime.now(UTC),
            device_id=device_id,
            direction=direction,
            topic=topic,
            kind=kind,
            size=len(payload),
            raw=payload.decode("utf-8", errors="replace")[:MAX_RAW_CHARS],
            parsed=parsed,
            valid=valid,
            error=error,
        )
        bucket = self._buckets.pop(device_id, None)
        if bucket is None:
            bucket = deque(maxlen=self._max_entries)
            if len(self._buckets) >= self._max_devices:
                del self._buckets[next(iter(self._buckets))]
        # Re-inserted so the dict stays ordered from least to most recently active device
        self._buckets[device_id] = bucket
        bucket.append(entry)
        return entry

    def entries(
        self,
        device_id: str,
        limit: int = 500,
        kind: str | None = None,
        direction: Direction | None = None,
    ) -> list[JournalEntry]:
        """The newest entries of one device first, optionally of one kind or direction."""
        matches = (
            entry
            for entry in reversed(self._buckets.get(device_id, ()))
            if (kind is None or entry.kind == kind) and (direction is None or entry.direction == direction)
        )
        return list(itertools.islice(matches, limit))

    def clear(self, device_id: str) -> None:
        self._buckets.pop(device_id, None)
