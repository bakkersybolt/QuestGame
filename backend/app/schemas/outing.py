"""Outings (#6 Rondjes, #7 Rondje; admin only) and the measurement between track A and B (sprint 6).

Display rules (build plan sprint 6, "Gedeelde weergaveregels"): newest first (`started_at`, then `id`
descending), pages of 20; the outdoor score with 2 decimals (the frontend shows >= 0.5 as "buiten"); energy a
whole number 0-100 (`energy_gained` may be 0); `activity` per minute counts the seconds s/w/r (sum <= 60).
"""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from app.models.outing import OutingStatus
from app.schemas.console import QuestRead
from app.schemas.device import UtcDatetime

# #6 asks for pages of this size; GET /outings refuses a larger `limit` (422)
OUTINGS_PAGE_SIZE = 20
OUTINGS_MAX_LIMIT = 100


class Requirement(StrEnum):
    """What a requirement of a quest measures (`RequirementResult.requirement`), one per quest type."""

    # run_intervals: valid runs (>= seconds - 2 s), asked = runs
    RUNS = "runs"
    # stand_still: the longest still stretch in seconds (gaps <= 2 s), asked = seconds
    STILL_SECONDS = "still_seconds"
    # be_outside: outdoor seconds, asked = minutes x 60
    OUTDOOR_SECONDS = "outdoor_seconds"
    # go_to_place: the smallest target_distance_m in the outing, asked = radius_m (met when measured <= asked)
    TARGET_DISTANCE_M = "target_distance_m"


class OutingRunRead(BaseModel):
    """One run: consecutive `r` seconds, gaps of at most 2 s (`w`/`-`) included."""

    start_s: int = Field(ge=0, description="Seconden vanaf het begin van het rondje")
    duration_s: int = Field(ge=1)


class ActivityCounts(BaseModel):
    """Seconds still, walking and running in one minute; seconds without a measurement do not count."""

    s: int = Field(ge=0, le=60)
    w: int = Field(ge=0, le=60)
    r: int = Field(ge=0, le=60)


class TimelineMinute(BaseModel):
    minute: int = Field(ge=0, description="Minuut vanaf het begin van het rondje")
    activity: ActivityCounts
    outdoor_score: float = Field(ge=0, le=1, description="0-1, twee decimalen; >= 0,5 is buiten")


class RequirementResult(BaseModel):
    requirement: Requirement
    asked: int = Field(description="Gevraagd, in de eenheid van requirement (aantal, seconden of meters)")
    measured: int | None = Field(description="Gemeten; null als er niets te meten viel (bijv. geen GPS-fix)")
    met: bool


class OutingMeasurement(BaseModel):
    """What track A measures in an outing (`measure_outing`) and track B evaluates (`evaluate_outing`).

    `runs` holds every run stretch; the evaluation decides which ones count for the quest (>= seconds - 2 s).
    """

    outdoor_seconds: int = Field(ge=0)
    steps: int = Field(ge=0)
    runs: list[OutingRunRead]
    # The smallest target_distance_m in the outing; None without any (no target or no GPS fix)
    min_target_distance_m: int | None = Field(ge=0)
    # The longest still stretch in seconds (gaps <= 2 s)
    longest_still_s: int = Field(ge=0)
    timeline: list[TimelineMinute]
    # False when Open-Meteo gave no weather: the score used only satellites and wifi
    weather_used: bool


class OutingResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    outdoor_seconds: int
    steps: int
    runs: list[OutingRunRead]
    passed: bool | None = Field(description="null als er geen opdracht openstond")
    energy_gained: int = Field(ge=0, le=100)
    fraction: float | None = Field(
        ge=0, le=1, description="Deel van de opdracht dat gehaald is; null zonder opdracht"
    )
    details: list[RequirementResult] = Field(description="Per eis van de opdracht; leeg zonder opdracht")
    weather_used: bool = Field(description="false = zonder weergegevens berekend (Open-Meteo faalde)")


class OutingListItem(BaseModel):
    """One row of #6; the result fields stay null until the outing is evaluated."""

    id: int
    device_id: str
    device_name: str
    status: OutingStatus
    started_at: UtcDatetime
    ended_at: UtcDatetime | None = Field(description="null zolang er stukken binnenkomen (receiving)")
    quest_type: str | None = Field(description="Type van de opdracht die openstond; null zonder opdracht")
    outdoor_seconds: int | None
    run_count: int | None = Field(description="Aantal renstukken (alle, ook te korte)")
    passed: bool | None
    fraction: float | None
    energy_gained: int | None


class OutingList(BaseModel):
    items: list[OutingListItem]
    total: int = Field(ge=0, description="Alle rondjes (met het filter device), voor de paginering")


class OutingRead(BaseModel):
    """#7: one outing with its quest, result and timeline."""

    id: int
    device_id: str
    device_name: str
    status: OutingStatus
    started_at: UtcDatetime
    ended_at: UtcDatetime | None
    quest: QuestRead | None = Field(
        description="De opdracht die bij het begin openstond (ook als hij nu niet meer open is)"
    )
    result: OutingResultRead | None = Field(description="null tot de eerste beoordeling")
    timeline: list[TimelineMinute] = Field(description="Per minuut; leeg tot de eerste beoordeling")
    chunks_received: int = Field(ge=0, description="Ontvangen logstukken in de periode van het rondje")
