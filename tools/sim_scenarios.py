"""The continuous log of the simulator (sprint 6): scenarios, the chunk store and the send window.

No MQTT in here, so the tests can drive it with their own clock; `simulate_device.py` connects it to the
broker. The chunks come from the generator of the shared test data
(`backend/tests/fixtures/log_chunks/make_fixtures.py`), so a scenario sends exactly the chunks of its fixture.

Scenarios (`--scenario`), each a list of steps; one step = one boot of the communicator (one `session_id`):

- `full`: the afternoon of `afternoon.json` (3 runs of 22 s: the first quest done, 30%).
- `partial`: `partial.json` (2 of 3 runs: "deels gehaald", 25%).
- `go_to_place`: `go_to_place.json` (6 m from the place, radius 10).
- `no_time`: `no_time.json` (`boot_epoch` null: stored and acknowledged, no outing).
- `first_contact_series`: "Klaar als" step 1 of sprint 6: `partial`, `one_run` (the follow-up, 35%: first
  contact), then the series after the first contact (be_outside 10 min, stand_still 30 s, run_intervals
  4x 20 s) up to 100%. The steps run one after another: the next step starts when every chunk of the
  previous one is acknowledged plus a pause, so the backend has evaluated the outing and opened the next
  quest. `--step N` plays only step N (1-based).

By default every step gets a new random `session_id` and its times are shifted so the log ends at the
moment the step starts (an afternoon in the past, sent after coming home). `fixture_times=True` keeps the
`session_id` and times of the fixture.
"""

import json
import os
import secrets
import sys
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "backend" / "tests" / "fixtures" / "log_chunks"
sys.path.insert(0, str(FIXTURES))
sys.path.insert(0, str(ROOT / "backend"))

import make_fixtures  # noqa: E402 - the generator of the shared test data, found through the path above

from app.services.quest_catalog import ONBOARDING_SERIES  # noqa: E402 - backend found through the path above

Chunk = dict[str, Any]
ChunkKey = tuple[str, int]

# Like the firmware (LOG_CHUNK_WINDOW, LOG_CHUNK_RESEND_AFTER_S in the contract)
WINDOW = 4
RESEND_AFTER_S = 30.0
# With --speed the resend time-out shrinks with it, but never below this
MIN_RESEND_AFTER_S = 1.0
DEFAULT_SPEED = 60.0  # one log minute per second


def key(chunk: Chunk) -> ChunkKey:
    return (chunk["session_id"], chunk["seq"])


def new_session_id() -> str:
    """Like the firmware at every boot: 8 random hex characters."""
    return secrets.token_hex(4)


def log_end(chunks: list[Chunk]) -> int | None:
    """Unix seconds just after the last second of the log; None for a session without clock time."""
    last = chunks[-1]
    if last["boot_epoch"] is None:
        return None
    return last["boot_epoch"] + last["start_ms"] // 1000 + len(last["activity"])


def retime(chunks: list[Chunk], end_epoch: int, session_id: str) -> list[Chunk]:
    """The same chunks with a new session_id, shifted by whole minutes so the log ends at most a minute
    before `end_epoch` (boot_epoch null stays null). Whole minutes keep the clock minutes of the fixture: the
    backend cuts outings per clock minute, so another alignment could change how many indoor minutes close an
    outing. Activity, steps, signals, seq and start_ms do not change."""
    end = log_end(chunks)
    shift = 0 if end is None else (end_epoch - end) // 60 * 60
    return [
        {
            **chunk,
            "session_id": session_id,
            "boot_epoch": None if chunk["boot_epoch"] is None else chunk["boot_epoch"] + shift,
        }
        for chunk in chunks
    ]


def chunk_text(chunk: Chunk) -> str:
    """E.g. "3f9a1c2e/12 (60 s, 22 r)", like watch_device shows a chunk."""
    activity = chunk["activity"]
    return f"{chunk['session_id']}/{chunk['seq']} ({len(activity)} s, {activity.count('r')} r)"


# --- The scenarios ------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Step:
    name: str
    description: str
    # The quest that should be open when the step is played (informational; the backend decides)
    quest: dict[str, Any] | None
    make: Callable[[], list[Chunk]]
    # The fixture in backend/tests/fixtures/log_chunks/ with exactly these chunks, if any
    fixture: str | None = None

    def chunks(self, *, fixture_times: bool = False, now: float | None = None) -> list[Chunk]:
        chunks = self.make()
        if fixture_times:
            return chunks
        return retime(chunks, int(time.time() if now is None else now), new_session_id())


def _fixture_step(name: str, fixture: str) -> Step:
    scenario = make_fixtures.SCENARIOS[fixture]()
    description = " ".join(scenario.description.split())
    return Step(name, description, scenario.quest, scenario.chunks, fixture)


def _session(session_id: str, hour: int) -> make_fixtures.Session:
    return make_fixtures.Session(session_id, datetime(2026, 11, 7, hour, 0, tzinfo=UTC))


def series_be_outside() -> list[Chunk]:
    """Series step 1: 2 min indoors, 11 min outdoors (no runs), 5 min indoors."""
    session = _session("b1e0a75d", 17)
    session.minutes("indoor", 2).minutes("outdoor", 11).minutes("indoor", 5)
    return session.chunks()


def series_stand_still() -> list[Chunk]:
    """Series step 2: 2 min indoors, 4 min outdoors with 40 s standing still, 5 min indoors."""
    session = _session("57a2d511", 18)
    session.minutes("indoor", 2).minutes("outdoor", 4).minutes("indoor", 5)
    session.put(3 * 60 + 10, "s" * 40)
    return session.chunks()


def series_run_intervals() -> list[Chunk]:
    """Series step 3: 2 min indoors, 6 min outdoors with 4 runs of 22 s, 5 min indoors."""
    session = _session("4c3b2a19", 19)
    session.minutes("indoor", 2).minutes("outdoor", 6).minutes("indoor", 5)
    for second in (2 * 60 + 30, 3 * 60 + 40, 5 * 60 + 5, 6 * 60 + 20):
        session.run(second, "r" * 22)
    return session.chunks()


def _series_step(name: str, number: int, make: Callable[[], list[Chunk]]) -> Step:
    step = ONBOARDING_SERIES[number - 1]
    quest = {
        "quest_type": str(step.quest_type),
        "params": dict(step.params),
        "energy_reward": step.energy_reward,
    }
    return Step(name, " ".join((make.__doc__ or "").split()), quest, make)


def _first_contact_series() -> tuple[Step, ...]:
    return (
        _fixture_step("partial", "partial"),
        _fixture_step("one_run", "one_run"),
        _series_step("series_be_outside", 1, series_be_outside),
        _series_step("series_stand_still", 2, series_stand_still),
        _series_step("series_run_intervals", 3, series_run_intervals),
    )


SCENARIOS: dict[str, Callable[[], tuple[Step, ...]]] = {
    "full": lambda: (_fixture_step("full", "afternoon"),),
    "partial": lambda: (_fixture_step("partial", "partial"),),
    "first_contact_series": _first_contact_series,
    "go_to_place": lambda: (_fixture_step("go_to_place", "go_to_place"),),
    "no_time": lambda: (_fixture_step("no_time", "no_time"),),
}


def steps(scenario: str, step: int | None = None) -> tuple[Step, ...]:
    """The steps of a scenario, or only step `step` (1-based); ValueError for an unknown one."""
    if scenario not in SCENARIOS:
        raise ValueError(f"onbekend scenario '{scenario}' (kies uit {', '.join(SCENARIOS)})")
    all_steps = SCENARIOS[scenario]()
    if step is None:
        return all_steps
    if not 1 <= step <= len(all_steps):
        raise ValueError(f"scenario '{scenario}' heeft stap 1 t/m {len(all_steps)}")
    return (all_steps[step - 1],)


def resend_after_for(speed: float) -> float:
    """The resend time-out: 30 s like the firmware, shorter with --speed (never below 1 s)."""
    if speed <= 1:
        return RESEND_AFTER_S
    return max(MIN_RESEND_AFTER_S, RESEND_AFTER_S / speed)


# --- The chunk store (the "flash") and the send window -----------------------------------------------------


@dataclass
class ChunkStore:
    """The unacknowledged chunks, oldest first; like the log on LittleFS a chunk is only deleted after its
    ack. With a `path` every change is written to that file (atomically), so a next start goes on where
    this one stopped."""

    path: Path | None = None
    pending: list[Chunk] = field(default_factory=list)

    @classmethod
    def open(cls, path: Path | None) -> "ChunkStore":
        store = cls(path)
        if path is not None and path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            store.pending = list(data.get("pending", []))
        return store

    def save(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps({"pending": self.pending}, separators=(",", ":")), encoding="utf-8")
        os.replace(tmp, self.path)

    def clear(self) -> None:
        self.pending = []
        if self.path is not None and self.path.exists():
            self.path.unlink()

    def add(self, chunks: Iterable[Chunk]) -> None:
        known = {key(chunk) for chunk in self.pending}
        self.pending.extend(chunk for chunk in chunks if key(chunk) not in known)
        self.save()

    def remove(self, chunk_key: ChunkKey) -> bool:
        """Deletes the chunk; False when it was not in the store (a duplicate or unknown ack)."""
        for index, chunk in enumerate(self.pending):
            if key(chunk) == chunk_key:
                del self.pending[index]
                self.save()
                return True
        return False

    def __len__(self) -> int:
        return len(self.pending)


@dataclass
class LogSender:
    """Like log_sync in the firmware: at most `window` chunks unacknowledged ahead, oldest first; a chunk
    without an ack after `resend_after` seconds goes again. `due()` says what to publish now."""

    store: ChunkStore
    window: int = WINDOW
    resend_after: float = RESEND_AFTER_S
    clock: Callable[[], float] = time.monotonic
    # Sent and not yet acknowledged: key -> when it was (last) sent
    in_flight: dict[ChunkKey, float] = field(default_factory=dict)
    sent: int = 0  # first sends
    resent: int = 0
    acked: int = 0
    duplicate_acks: int = 0

    def due(self) -> list[tuple[Chunk, bool]]:
        """The chunks to publish now, as (chunk, is_resend); marks them as sent."""
        now = self.clock()
        pending = {key(chunk): chunk for chunk in self.store.pending}
        # A chunk that left the store (acked) is no longer in flight
        self.in_flight = {k: t for k, t in self.in_flight.items() if k in pending}
        out: list[tuple[Chunk, bool]] = []
        for chunk_key, sent_at in self.in_flight.items():
            if now - sent_at >= self.resend_after:
                self.in_flight[chunk_key] = now
                self.resent += 1
                out.append((pending[chunk_key], True))
        for chunk in self.store.pending:
            if len(self.in_flight) >= self.window:
                break
            if key(chunk) not in self.in_flight:
                self.in_flight[key(chunk)] = now
                self.sent += 1
                out.append((chunk, False))
        return out

    def ack(self, chunk_key: ChunkKey) -> bool:
        """Processes a log_chunk_ack: True when the chunk was deleted, False for a duplicate ack."""
        self.in_flight.pop(chunk_key, None)
        if self.store.remove(chunk_key):
            self.acked += 1
            return True
        self.duplicate_acks += 1
        return False

    def reconnected(self) -> None:
        """After a new connection everything unacknowledged goes again, oldest first."""
        self.in_flight.clear()

    @property
    def idle(self) -> bool:
        return len(self.store) == 0
