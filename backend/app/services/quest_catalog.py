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


QUEST_CATALOG: dict[QuestType, type[_Params]] = {
    QuestType.RUN_INTERVALS: RunIntervalsParams,
    QuestType.STAND_STILL: StandStillParams,
    QuestType.BE_OUTSIDE: BeOutsideParams,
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
