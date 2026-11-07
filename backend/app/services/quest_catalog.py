"""The quest catalog: the quest types with a fixed parameter schema and limits (04-datamodel.md).

Not in the database: the backend checks every quest (also one Claude writes, sprint 8) against these schemas.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class QuestType(StrEnum):
    RUN_INTERVALS = "run_intervals"
    STAND_STILL = "stand_still"
    BE_OUTSIDE = "be_outside"
    GO_TO_PLACE = "go_to_place"


class _Params(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RunIntervalsParams(_Params):
    """Run `runs` times for `seconds` each; measured with activity = run."""

    runs: int = Field(ge=1, le=5)
    seconds: int = Field(ge=10, le=60)


class StandStillParams(_Params):
    """Stand still for `seconds`, optionally at a place (checked only with GPS, after the PoC)."""

    seconds: int = Field(ge=10, le=120)
    place_id: int | None = None


class BeOutsideParams(_Params):
    """Be outside for `minutes`; measured with the outdoor score."""

    minutes: int = Field(ge=5, le=60)


GO_TO_PLACE_RADIUS_M_MIN = 5
GO_TO_PLACE_RADIUS_M_MAX = 30
GO_TO_PLACE_RADIUS_M_DEFAULT = 10


class GoToPlaceParams(_Params):
    """Go to the place `place_id`; arrived within `radius_m` metres (the compass of the ring points there).

    `place_id` is also stored in `quests.place_id`, so the compass and the map find the target.
    """

    place_id: int
    radius_m: int = Field(
        default=GO_TO_PLACE_RADIUS_M_DEFAULT, ge=GO_TO_PLACE_RADIUS_M_MIN, le=GO_TO_PLACE_RADIUS_M_MAX
    )


QUEST_CATALOG: dict[QuestType, type[_Params]] = {
    QuestType.RUN_INTERVALS: RunIntervalsParams,
    QuestType.STAND_STILL: StandStillParams,
    QuestType.BE_OUTSIDE: BeOutsideParams,
    QuestType.GO_TO_PLACE: GoToPlaceParams,
}


class UnknownQuestType(ValueError):
    pass


def validate_params(quest_type: str, params: dict[str, Any]) -> dict[str, Any]:
    """The params checked against the schema of the type (pydantic.ValidationError when they do not fit),
    as stored in `quests.params`; UnknownQuestType for a type that is not in the catalog."""
    try:
        model = QUEST_CATALOG[QuestType(quest_type)]
    except ValueError as error:
        raise UnknownQuestType(quest_type) from error
    return model.model_validate(params).model_dump(exclude_none=True)


# The first quest after linking (Besluiten, "Koppelen", sprint 5 build plan)
ONBOARDING_QUEST_TYPE = QuestType.RUN_INTERVALS
ONBOARDING_QUEST_PARAMS: dict[str, Any] = {"runs": 3, "seconds": 20}
ONBOARDING_QUEST_REWARD = 30
ONBOARDING_QUEST_INSTRUCTION = "Ren 3 keer kort, telkens 20 tellen. Neem alleen je communicator mee."

# The test quest that the admin gives on #9 (POST /player/test-quest, source `test`; sprint 5b build plan)
GO_TO_PLACE_REWARD = 10
GO_TO_PLACE_INSTRUCTION = "Ga naar {place}. Volg het licht van je communicator."


def go_to_place_instruction(place_name: str) -> str:
    return GO_TO_PLACE_INSTRUCTION.format(place=place_name)


# --- Energy, the series after the first contact and the fixed messages (sprint 6) ---------------------------
# The texts are for the game designer to change: they live only here (build plan sprint 6, Besluiten).

MAX_COMM_ENERGY = 100
# When comm_energy goes from below to at least this value (once), the buddy makes the first contact
FIRST_CONTACT_ENERGY = 35


@dataclass(frozen=True)
class SeriesStep:
    """One quest of the fixed series after the first contact (source `onboarding`)."""

    quest_type: QuestType
    params: Mapping[str, Any]
    energy_reward: int
    instruction: str

    def __post_init__(self) -> None:
        # Read-only copy, so nobody changes the catalog by accident; use dict(step.params) for a quest
        object.__setattr__(self, "params", MappingProxyType(dict(self.params)))


# After the first quest (30, to 35%), each step once the previous one is `completed`; at 100% no new quest
ONBOARDING_SERIES: tuple[SeriesStep, ...] = (
    SeriesStep(
        QuestType.BE_OUTSIDE,
        {"minutes": 10},
        25,
        "Blijf 10 minuten buiten. Je communicator vangt dan meer signaal op.",
    ),
    SeriesStep(
        QuestType.STAND_STILL,
        {"seconds": 30},
        15,
        "Sta 30 tellen helemaal stil. Dan kan de communicator Overzij beter horen.",
    ),
    SeriesStep(
        QuestType.RUN_INTERVALS,
        {"runs": 4, "seconds": 20},
        25,
        "Ren 4 keer kort, telkens 20 tellen.",
    ),
)


def series_step(quest_type: str, params: Mapping[str, Any]) -> int | None:
    """The 1-based step of ONBOARDING_SERIES with this type and these params; None for any other quest (also
    the first onboarding quest, which comes before the series, and a follow-up)."""
    for number, step in enumerate(ONBOARDING_SERIES, start=1):
        if step.quest_type == quest_type and dict(step.params) == dict(params):
            return number
    return None


# The first contact: a half message of the buddy (clarity 45) and a video call that breaks off (noise)
FIRST_CONTACT_TEMPLATE = "onboarding_first_contact"
FIRST_CONTACT_CLARITY = 45
FIRST_CONTACT_TEXT = (
    "Nieuwe wachter… ben jij daar? De Grauwte heeft toegeslagen. De verbinding werkt niet goed. "
    "Laad je communicator helemaal op. Ik stuur snel een nieuw bericht."
)
FIRST_CONTACT_VIDEO_TEMPLATE = "onboarding_first_contact_video"
FIRST_CONTACT_VIDEO_CLARITY = 0
FIRST_CONTACT_VIDEO_TEXT = "Beeldoproep van {name}… verbinding verbroken"

# At 100%: a clear message of the buddy, and no new quest (what comes next is sprint 8)
FULLY_CHARGED_TEMPLATE = "onboarding_fully_charged"
FULLY_CHARGED_CLARITY = 100
FULLY_CHARGED_TEXT = (
    "Nu hoor ik je goed! Ik ben {name}. Overzij is grijs geworden en wij wachters slapen bijna allemaal. "
    "Help jij ons de kleur terug te brengen? Ik vertel je snel meer."
)


def first_contact_video_text(guardian_name: str) -> str:
    return FIRST_CONTACT_VIDEO_TEXT.format(name=guardian_name)


def fully_charged_text(guardian_name: str) -> str:
    return FULLY_CHARGED_TEXT.format(name=guardian_name)


# Only these types can be partly done (in proportion); stand_still and go_to_place are done or not
PARTIAL_QUEST_TYPES = (QuestType.RUN_INTERVALS, QuestType.BE_OUTSIDE)


def follow_up_instruction(quest_type: str, params: Mapping[str, Any]) -> str:
    """The instruction of a follow-up quest for the part that was missing; `params` are those of the
    follow-up itself (e.g. {"runs": 1, "seconds": 20} after 2 of 3 runs). ValueError for a type that cannot
    be partly done (PARTIAL_QUEST_TYPES)."""
    if quest_type == QuestType.RUN_INTERVALS:
        runs, seconds = int(params["runs"]), int(params["seconds"])
        if runs == 1:
            return f"Nog 1 keer rennen! Ren nog 1 keer kort, {seconds} tellen."
        return f"Nog {runs} keer rennen! Ren nog {runs} keer kort, telkens {seconds} tellen."
    if quest_type == QuestType.BE_OUTSIDE:
        minutes = int(params["minutes"])
        return f"Nog {minutes} minuten buiten! Blijf nog {minutes} minuten buiten."
    raise ValueError(f"{quest_type} kan niet deels gehaald worden")
