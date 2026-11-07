"""The quest catalog: the quest types with a fixed parameter schema and limits (04-datamodel.md).

Not in the database: the backend checks every quest (also one Claude writes, sprint 8) against these schemas.
"""

from enum import StrEnum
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
