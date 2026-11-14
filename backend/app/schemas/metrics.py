"""#12 Metingen (sprint 6b, admin only): the tiles "Nu", the timeline and the live game events.

Display rules (build plan sprint 6b, "Gedeelde weergaveregels"): times in UTC from the API, shown in
Europe/Amsterdam; the outdoor score with 2 decimals. Default resolution by the length of the period
(`default_resolution`; the frontend mirrors it in services/metrics.ts).
"""

from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.game_event import GameEventKind
from app.models.outing import OutingStatus
from app.schemas.device import UtcDatetime
from app.schemas.outing import ActivityCounts


class Resolution(StrEnum):
    MINUTE = "minute"
    QUARTER = "15m"
    HOUR = "hour"
    DAY = "day"


# (longest period, resolution): <= 1 day per minute, <= 7 days per 15 min, <= 31 days per hour, else day
RESOLUTION_STEPS: tuple[tuple[timedelta, Resolution], ...] = (
    (timedelta(days=1), Resolution.MINUTE),
    (timedelta(days=7), Resolution.QUARTER),
    (timedelta(days=31), Resolution.HOUR),
)


def default_resolution(start: datetime, end: datetime) -> Resolution:
    """The resolution for the period [start, end) when the request names none."""
    length = end - start
    for longest, resolution in RESOLUTION_STEPS:
        if length <= longest:
            return resolution
    return Resolution.DAY


# --- Game events -----------------------------------------------------------------------------------------


class GameEventRead(BaseModel):
    """One game event (also live as `{"type": "game_event", ...}` on /devices/stream)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    player_id: int
    occurred_at: UtcDatetime
    kind: GameEventKind
    energy_before: int | None = None
    energy_after: int | None = None
    quest_id: int | None = None
    outing_id: int | None = None
    message_id: int | None = None
    detail: dict[str, Any] | None = None


# --- GET /metrics/now --------------------------------------------------------------------------------------


class NowDevice(BaseModel):
    device_id: str
    name: str
    online: bool
    last_seen_at: UtcDatetime | None
    firmware: str | None


class NowEnergy(BaseModel):
    value: int = Field(ge=0, le=100)
    # The last `energy_changed` (what caused it: its quest or outing); None before the first one
    last_change: GameEventRead | None


class NowQuest(BaseModel):
    id: int
    quest_type: str
    instruction: str
    reward: int
    # Place in the series after the first contact (1-3), None outside the series
    series_step: int | None
    series_total: int | None


class NowBattery(BaseModel):
    pct: int = Field(ge=0, le=100)
    measured_at: UtcDatetime
    # Estimate from the last hours of measurements; None when it cannot be estimated
    hours_left: float | None


class NowSensors(BaseModel):
    # How many components are not `ok`, and the first one as text
    not_ok: int = Field(ge=0)
    first: str | None


class MetricsNowRead(BaseModel):
    device: NowDevice | None
    energy: NowEnergy | None
    quest: NowQuest | None
    battery: NowBattery | None
    sensors: NowSensors


# --- GET /metrics/timeline ---------------------------------------------------------------------------------


class ValueStats(BaseModel):
    avg: float
    min: float
    max: float


class SlotWeather(BaseModel):
    temp_c: float | None
    humidity: float | None


class SensorSlot(BaseModel):
    """One time slot (minute, 15 minutes, hour or day) of the sensor lanes."""

    start: UtcDatetime
    activity: ActivityCounts
    steps: int = Field(ge=0)
    # Per log key and telemetry measurement; null = not measured in this slot
    values: dict[str, ValueStats | None]
    weather: SlotWeather | None


class OutdoorScoreSlot(BaseModel):
    start: UtcDatetime
    outdoor_score: float | None


class TimelineRun(BaseModel):
    """A run stretch (outings.stretches with the active settings)."""

    start: UtcDatetime
    end: UtcDatetime
    # True = long enough to count ("telt mee"), False = too short
    counts: bool


class TimelineOuting(BaseModel):
    id: int
    started_at: UtcDatetime
    ended_at: UtcDatetime | None
    status: OutingStatus
    passed: bool | None
    settings_version: int | None
    # When the evaluation was written (the line "beoordeeld"); None before
    evaluated_at: UtcDatetime | None
    # First log chunk received after the outing ended (the line "log binnen"); None before
    log_received_at: UtcDatetime | None = None


class TimelineDerived(BaseModel):
    outdoor_score: list[OutdoorScoreSlot]
    runs: list[TimelineRun]
    outings: list[TimelineOuting]


class GameState(BaseModel):
    """The state of the game at `from`, so the lanes start at the right level."""

    comm_energy: int | None
    open_quest_id: int | None
    mode: str | None


class TimelineGame(BaseModel):
    state_at_from: GameState
    events: list[GameEventRead]


class UpcomingQuest(BaseModel):
    quest_type: str
    instruction: str
    reward: int


class TimelineRead(BaseModel):
    model_config = ConfigDict(populate_by_name=True, serialize_by_alias=True)

    from_: UtcDatetime = Field(alias="from")
    to: UtcDatetime
    resolution: Resolution
    device_id: str | None
    sensors: list[SensorSlot]
    derived: TimelineDerived
    game: TimelineGame
    upcoming: list[UpcomingQuest]
