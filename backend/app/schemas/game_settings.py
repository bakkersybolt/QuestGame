"""The game settings on #12, tab Instellingen (sprint 6b, plak 34-35; admin only).

`GameSettingsValuesIn` is built from SETTING_DEFS: one optional field per setting with its range, unknown keys
refused. So a value out of range or an unknown key gives 422 with `loc` = ["body", "values", <key>] (build
plan sprint 6b, foutcodetabel); the frontend writes the text with the min-max from the definition.
"""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, create_model

from app.models.game_settings import GAME_SETTINGS_NOTE_MAX
from app.schemas.device import UtcDatetime
from app.services.game_settings_defs import SETTING_DEFS, SettingDef, SettingGroup


def _value_field(definition: SettingDef) -> tuple[Any, Any]:
    kind = int if definition.is_int else float
    return (kind | None, Field(default=None, ge=definition.min, le=definition.max))


GameSettingsValuesIn = create_model(  # type: ignore[call-overload] - dynamic fields from SETTING_DEFS
    "GameSettingsValuesIn",
    __config__=ConfigDict(extra="forbid"),
    **{definition.key: _value_field(definition) for definition in SETTING_DEFS},
)
GameSettingsValuesIn.__doc__ = "Chosen values per key; a missing key keeps its default."


def chosen_values(values: BaseModel) -> dict[str, int | float]:
    """The keys that were given (without the ones left out)."""
    return {key: value for key, value in values.model_dump(exclude_none=True).items()}


class Recalculate(StrEnum):
    # Only new outings use the new version
    NONE = "none"
    # Also all closed outings are calculated again (not the energy or the quests)
    ALL = "all"


class GameSettingRead(BaseModel):
    key: str
    group: SettingGroup
    value: float
    default: float
    min: float
    max: float
    step: float
    unit: str
    label: str
    help: str


class GameSettingsRead(BaseModel):
    """The active version (0 = the defaults, no row) with every setting."""

    version: int = Field(ge=0)
    note: str | None
    created_at: UtcDatetime | None
    settings: list[GameSettingRead]


class GameSettingChange(BaseModel):
    key: str
    before: float
    after: float


class GameSettingsVersionRead(BaseModel):
    version: int = Field(ge=1)
    note: str | None
    created_at: UtcDatetime
    is_active: bool
    # Compared with the version before it (the defaults for version 1)
    changes: list[GameSettingChange]


class GameSettingsPreviewRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    values: GameSettingsValuesIn  # type: ignore[valid-type] - dynamic model from SETTING_DEFS
    # Only outings that started in [from, to); without them all outings (no time limit)
    from_: datetime | None = Field(default=None, alias="from")
    to: datetime | None = None


class OutingCalculation(BaseModel):
    outdoor_seconds: int
    # Run stretches that count for the quest
    runs: int
    fraction: float | None
    passed: bool | None


class PreviewOuting(BaseModel):
    outing_id: int
    started_at: UtcDatetime
    quest_type: str | None
    old: OutingCalculation
    new: OutingCalculation
    passed_changed: bool


class GameSettingsPreviewRead(BaseModel):
    """Outings that change `passed` first, then newest first."""

    outings: list[PreviewOuting]
    skipped_receiving: int = Field(ge=0)


class GameSettingsUpdate(BaseModel):
    values: GameSettingsValuesIn  # type: ignore[valid-type] - dynamic model from SETTING_DEFS
    note: str | None = Field(default=None, max_length=GAME_SETTINGS_NOTE_MAX)
    recalculate: Recalculate = Recalculate.NONE


class GameSettingsSaved(BaseModel):
    version: int = Field(ge=1)
    recalculated: int = Field(ge=0)
    skipped_receiving: int = Field(ge=0)
