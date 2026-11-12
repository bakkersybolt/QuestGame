"""The sample log of the communicator (sprint 6): log chunks as the firmware sends them, per scenario.

The only source for the shape of a log chunk in the tests (build plan sprint 6, "Gedeelde testdata"). Writes
`<scenario>.json` (a list of `log_chunk` payloads) and `expected.json` (what the backend must derive from
them) next to this file:

    backend/.venv/bin/python backend/tests/fixtures/log_chunks/make_fixtures.py

Standard library only, so the simulator (tools/) can import it too: `Session` builds any afternoon second by
second, `SCENARIOS` holds the fixtures. `expected.json` comes from what each scenario *puts* in the log (the
outdoor minutes, the runs); `backend/tests/test_log_chunk_fixtures.py` recalculates it from the chunks with
the rules of the build plan, so both have to agree.
"""

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent

CHUNK_SECONDS = 60
SIGNAL_INTERVAL_S = 10
VERSION = 1

# The weather that Open-Meteo answers in the tests (per hour, the same all afternoon)
WEATHER = {"temp_c": 12.0, "humidity": 80.0}

# Signals per place. Indoors: no satellites, strong home wifi, warm and dry (score 0). Outdoors: 8 satellites,
# no home wifi, the weather of WEATHER (score 1). At the door: 4 satellites and weak home wifi, close to the
# weather (score 0.65, and exactly 0.5 without weather: still outside).
INDOOR = {"gps_sats": 0, "temp_c": 21.4, "humidity": 45.0, "wifi_rssi": -52}
OUTDOOR = {"gps_sats": 8, "temp_c": 12.3, "humidity": 81.0, "wifi_rssi": None}
DOORSTEP = {"gps_sats": 4, "temp_c": 13.1, "humidity": 78.5, "wifi_rssi": -84}
PLACES = {"indoor": INDOOR, "outdoor": OUTDOOR, "doorstep": DOORSTEP}
OUTDOOR_PLACES = ("outdoor", "doorstep")

# One minute of activity (60 characters): sitting indoors with a short walk, and walking outdoors with a pause
INDOOR_MINUTE = "s" * 25 + "w" * 10 + "s" * 20 + "--" + "s" * 3
OUTDOOR_MINUTE = "w" * 30 + "s" * 5 + "w" * 25
STEPS_PER_SECOND = {"s": 0, "w": 2, "r": 3, "-": 0}


def epoch(moment: datetime) -> int:
    return int(moment.timestamp())


def iso(seconds: int) -> str:
    return datetime.fromtimestamp(seconds, UTC).isoformat().replace("+00:00", "Z")


@dataclass
class Session:
    """One boot of the communicator, built minute by minute; `chunks()` cuts it into log chunks.

    Minute 0 starts at `start` (a whole minute of real time) with uptime `first_ms`; the device booted
    `first_ms` earlier. `start=None` gives a session without clock time (`boot_epoch: null`).
    """

    session_id: str
    start: datetime | None
    first_ms: int = 4_000
    battery_pct: int = 90
    activity: list[str] = field(default_factory=list)
    places: list[str] = field(default_factory=list)
    # Per minute index: the target distance (m) of the 6 signals, only in compass mode target with a fix
    distances: dict[int, list[int]] = field(default_factory=dict)
    # What the scenario put in: runs as (second, duration) from minute 0
    runs: list[tuple[int, int]] = field(default_factory=list)

    @property
    def boot_epoch(self) -> int | None:
        return None if self.start is None else epoch(self.start) - self.first_ms // 1000

    def minutes(self, place: str, count: int, pattern: str | None = None) -> "Session":
        """`count` minutes at `place` (indoor, outdoor, doorstep) with the default activity of that place."""
        minute = pattern or (INDOOR_MINUTE if place == "indoor" else OUTDOOR_MINUTE)
        assert len(minute) == CHUNK_SECONDS
        for _ in range(count):
            self.activity.extend(minute)
            self.places.append(place)
        return self

    def put(self, second: int, pattern: str) -> "Session":
        """Overwrites the activity from `second` (from minute 0) with `pattern`, e.g. a still stretch."""
        assert second + len(pattern) <= len(self.activity), "put: past the end of the session"
        self.activity[second : second + len(pattern)] = list(pattern)
        return self

    def run(self, second: int, pattern: str) -> "Session":
        """A run: `pattern` of `r` with gaps of at most 2 s (`w`/`-`) inside; recorded as one intended run."""
        assert pattern[0] == "r" and pattern[-1] == "r", "a run starts and ends with r"
        self.runs.append((second, len(pattern)))
        return self.put(second, pattern)

    def target(self, minute: int, distances: list[int]) -> "Session":
        assert len(distances) == CHUNK_SECONDS // SIGNAL_INTERVAL_S
        self.distances[minute] = distances
        return self

    def chunks(self, last_seconds: int | None = None, first_seq: int = 0) -> list[dict[str, Any]]:
        """The log chunks of the session (one per minute); `last_seconds` shortens the last one (the chunk the
        device closes before sending)."""
        total = len(self.places)
        chunks = []
        for minute in range(total):
            length = last_seconds if (last_seconds and minute == total - 1) else CHUNK_SECONDS
            first = minute * CHUNK_SECONDS
            activity = "".join(self.activity[first : first + length])
            signals = []
            for t in range(0, length, SIGNAL_INTERVAL_S):
                signal: dict[str, Any] = {"t": t, **PLACES[self.places[minute]]}
                signal["battery_pct"] = self.battery_pct - minute // 5
                if minute in self.distances:
                    signal["target_distance_m"] = self.distances[minute][t // SIGNAL_INTERVAL_S]
                signals.append(signal)
            chunks.append(
                {
                    "v": VERSION,
                    "session_id": self.session_id,
                    "seq": first_seq + minute,
                    "boot_epoch": self.boot_epoch,
                    "start_ms": self.first_ms + first * 1000,
                    "activity": activity,
                    "steps": [STEPS_PER_SECOND[a] for a in activity],
                    "signals": signals,
                }
            )
        return chunks

    def outings(self, quest: dict[str, Any] | None) -> list[dict[str, Any]]:
        """The intended outings: outdoor minutes with gaps of at most 2 indoor minutes, at least 2 outdoor
        minutes, the intended runs inside, and the result for `quest` (or None)."""
        if self.start is None:
            return []
        outdoor = [m for m, place in enumerate(self.places) if place in OUTDOOR_PLACES]
        groups: list[list[int]] = []
        for minute in outdoor:
            if groups and minute - groups[-1][-1] <= 3:  # at most 2 indoor minutes in between
                groups[-1].append(minute)
            else:
                groups.append([minute])
        result = []
        for group in groups:
            if len(group) < 2:
                continue
            first, last = group[0] * CHUNK_SECONDS, (group[-1] + 1) * CHUNK_SECONDS
            runs = [{"start_s": s - first, "duration_s": d} for s, d in self.runs if first <= s < last]
            span = self.activity[first:last]
            started = epoch(self.start) + first
            result.append(
                {
                    "started_at": iso(started),
                    "ended_at": iso(epoch(self.start) + last),
                    "outdoor_minutes": len(group),
                    "outdoor_seconds": len(group) * CHUNK_SECONDS,
                    "steps": sum(STEPS_PER_SECOND[a] for a in span),
                    "runs": runs,
                    "min_target_distance_m": min(
                        (d for m, ds in self.distances.items() if group[0] <= m <= group[-1] for d in ds),
                        default=None,
                    ),
                    "quest": quest,
                    **evaluate(quest, runs, len(group) * CHUNK_SECONDS, self.distances, group),
                }
            )
        return result


def evaluate(
    quest: dict[str, Any] | None,
    runs: list[dict[str, int]],
    outdoor_seconds: int,
    distances: dict[int, list[int]],
    group: list[int],
) -> dict[str, Any]:
    """The intended evaluation for run_intervals, be_outside and go_to_place (the types of the fixtures)."""
    if quest is None:
        return {"fraction": None, "energy_gained": 0, "passed": None}
    params, reward = quest["params"], quest["energy_reward"]
    if quest["quest_type"] == "run_intervals":
        valid = sum(1 for run in runs if run["duration_s"] >= params["seconds"] - 2)
        fraction = min(valid, params["runs"]) / params["runs"]
        extra = {"valid_runs": valid}
    elif quest["quest_type"] == "be_outside":
        fraction = min(1.0, outdoor_seconds / (params["minutes"] * 60))
        extra = {}
    elif quest["quest_type"] == "go_to_place":
        nearest = min(
            (d for m, ds in distances.items() if group[0] <= m <= group[-1] for d in ds), default=None
        )
        fraction = 1.0 if nearest is not None and nearest <= params["radius_m"] else 0.0
        extra = {}
    else:
        raise ValueError(quest["quest_type"])
    return {
        **extra,
        "fraction": round(fraction, 4),
        "energy_gained": round(reward * fraction),
        "passed": fraction == 1.0,
    }


# --- The scenarios ------------------------------------------------------------------------------------------

FIRST_QUEST = {"quest_type": "run_intervals", "params": {"runs": 3, "seconds": 20}, "energy_reward": 30}
FOLLOW_UP_ONE_RUN = {"quest_type": "run_intervals", "params": {"runs": 1, "seconds": 20}, "energy_reward": 10}
GO_TO_SHED = {"quest_type": "go_to_place", "params": {"radius_m": 10}, "energy_reward": 10}


@dataclass
class Scenario:
    description: str
    session: Session
    quest: dict[str, Any] | None
    last_seconds: int | None = None

    def chunks(self) -> list[dict[str, Any]]:
        return self.session.chunks(self.last_seconds)


def afternoon() -> Scenario:
    """10 min indoors, 12 min outdoors (the first at the doorstep) with 3 runs of 22 s, 6 min indoors (the
    last chunk 40 s). The first run has a gap of 1 s; the third crosses a minute boundary."""
    session = Session("3f9a1c2e", datetime(2026, 11, 7, 14, 0, tzinfo=UTC))
    session.minutes("indoor", 10).minutes("doorstep", 1).minutes("outdoor", 11).minutes("indoor", 6)
    session.run(12 * 60 + 5, "r" * 10 + "w" + "r" * 11)
    session.run(15 * 60 + 20, "r" * 22)
    session.run(18 * 60 + 50, "r" * 22)
    return Scenario(afternoon.__doc__ or "", session, FIRST_QUEST, last_seconds=40)


def partial() -> Scenario:
    """3 min indoors, 6 min outdoors, 1 min in the shed (indoor signals: a gap), 4 min outdoors, 5 min
    indoors. Runs of 18 s (with a gap of 2 s), 25 s and 15 s: 2 of 3 count for 3 x 20 s (>= 18 s)."""
    session = Session("a1b2c3d4", datetime(2026, 11, 7, 15, 0, tzinfo=UTC))
    session.minutes("indoor", 3).minutes("outdoor", 6).minutes("indoor", 1).minutes("outdoor", 4)
    session.minutes("indoor", 5)
    session.run(4 * 60 + 10, "r" * 8 + "ww" + "r" * 8)
    session.run(7 * 60 + 30, "r" * 25)
    session.run(11 * 60 + 15, "r" * 15)
    return Scenario(partial.__doc__ or "", session, FIRST_QUEST)


def one_run() -> Scenario:
    """The follow-up "Nog 1 keer rennen": 2 min indoors, 4 min outdoors with 1 run of 21 s, 5 min indoors."""
    session = Session("5e6f7a8b", datetime(2026, 11, 7, 16, 0, tzinfo=UTC))
    session.minutes("indoor", 2).minutes("outdoor", 4).minutes("indoor", 5)
    session.run(3 * 60 + 40, "r" * 21)
    return Scenario(one_run.__doc__ or "", session, FOLLOW_UP_ONE_RUN)


def go_to_place() -> Scenario:
    """2 min indoors, 8 min outdoors in compass mode target: the distance drops to 6 m (radius 10), then
    grows again; 5 min indoors. No runs."""
    session = Session("9c0d1e2f", datetime(2026, 11, 8, 10, 0, tzinfo=UTC))
    session.minutes("indoor", 2).minutes("outdoor", 8).minutes("indoor", 5)
    # One distance every 10 s: 80 m down to 6 m (signal 13, minute 4) and back up again
    path = [max(6, 80 - 6 * i) if i <= 13 else 6 + 5 * (i - 13) for i in range(48)]
    for minute in range(8):
        session.target(2 + minute, path[minute * 6 : minute * 6 + 6])
    return Scenario(go_to_place.__doc__ or "", session, GO_TO_SHED)


def no_time() -> Scenario:
    """A session that never had clock time (switched off before it saw wifi): boot_epoch null. Outdoors with a
    run, but it is stored and acknowledged without counting for outings."""
    session = Session("0f1e2d3c", None, first_ms=3_000)
    session.minutes("indoor", 2).minutes("outdoor", 5).minutes("indoor", 5)
    session.run(4 * 60, "r" * 22)
    return Scenario(no_time.__doc__ or "", session, FIRST_QUEST)


SCENARIOS: dict[str, Callable[[], Scenario]] = {
    "afternoon": afternoon,
    "partial": partial,
    "one_run": one_run,
    "go_to_place": go_to_place,
    "no_time": no_time,
}

RULES = (
    "Per fixture: the outings the backend must derive, with the quest that is open at the start. Times in "
    "UTC; runs in seconds from started_at. Every minute has 6 equal signals. Indoor minutes score 0, outdoor "
    "minutes 1 and the doorstep minute 0.65 (0.5 without the weather of `weather`), so the outdoor minutes "
    "are the same with and without Open-Meteo. fraction is rounded to 4 decimals (compare with "
    "pytest.approx(abs=1e-4)); valid_runs counts runs of at least seconds - 2. steps sums the steps of every "
    "second from started_at to ended_at."
)


def expected() -> dict[str, Any]:
    result: dict[str, Any] = {"_rules": RULES, "weather": WEATHER}
    for name, make in SCENARIOS.items():
        scenario = make()
        chunks = scenario.chunks()
        result[name] = {
            "description": " ".join(scenario.description.split()),
            "session_id": scenario.session.session_id,
            "boot_epoch": scenario.session.boot_epoch,
            "chunks": len(chunks),
            "seconds": sum(len(c["activity"]) for c in chunks),
            "outings": scenario.session.outings(scenario.quest),
        }
    return result


def render(data: Any) -> str:
    """JSON with one chunk per line: readable diffs, still small."""
    if isinstance(data, list):
        return "[\n" + ",\n".join(json.dumps(item, ensure_ascii=False) for item in data) + "\n]\n"
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def files() -> dict[str, str]:
    """File name -> content of every fixture."""
    out = {f"{name}.json": render(make().chunks()) for name, make in SCENARIOS.items()}
    out["expected.json"] = render(expected())
    return out


def write(directory: Path = HERE) -> list[Path]:
    paths = []
    for name, content in files().items():
        path = directory / name
        path.write_text(content, encoding="utf-8")
        paths.append(path)
    return paths


if __name__ == "__main__":
    for path in write(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE):
        print(path)
