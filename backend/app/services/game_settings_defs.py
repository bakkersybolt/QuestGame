"""The game settings (sprint 6b, 09-metingen.md "Tab Instellingen"): the definitions in the code, the chosen
values in `game_settings` (versions).

`GameSettingsValues` carries one set of values through the calculations (outdoor score, outings, runs,
energy); `GameSettingsValues.defaults()` gives exactly the values the code had before sprint 6b, so passing
the defaults changes nothing. `active_settings(db)` gives the active version and its values (version 0 = the
defaults, without a row).

Kept free of other services: outdoor_score, outings, evaluation and quest_catalog import this module.
"""

from dataclasses import asdict, dataclass, fields
from enum import StrEnum
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.game_settings import GameSettings


class SettingGroup(StrEnum):
    OUTDOOR_SCORE = "outdoor_score"
    OUTINGS = "outings"
    RUNS = "runs"
    ENERGY = "energy"


@dataclass(frozen=True)
class SettingDef:
    """One game setting: what the screen shows (label and help in Dutch) and what is allowed."""

    key: str
    group: SettingGroup
    default: float
    min: float
    max: float
    step: float
    unit: str
    label: str
    help: str

    @property
    def is_int(self) -> bool:
        return float(self.step).is_integer() and float(self.default).is_integer()


SETTING_DEFS: tuple[SettingDef, ...] = (
    # --- Outdoor score ---
    SettingDef(
        "sats_full", SettingGroup.OUTDOOR_SCORE, 6, 1, 20, 1, "satellieten", "Satellieten volledig",
        "Vanaf zoveel GPS-satellieten telt het signaal helemaal als buiten.",
    ),
    SettingDef(
        "sats_half", SettingGroup.OUTDOOR_SCORE, 3, 0, 20, 1, "satellieten", "Satellieten half",
        "Vanaf zoveel satellieten (maar minder dan volledig) telt het signaal half als buiten.",
    ),
    SettingDef(
        "wifi_weak_dbm", SettingGroup.OUTDOOR_SCORE, -80, -100, -40, 1, "dBm", "Wifi-grens",
        "Thuis-wifi zwakker dan dit telt half als buiten; niet gezien telt helemaal.",
    ),
    SettingDef(
        "temp_max_diff_c", SettingGroup.OUTDOOR_SCORE, 3.0, 0.5, 15, 0.5, "°C", "Temperatuurmarge",
        "Scheelt de gemeten temperatuur hooguit zoveel met het weer, dan wijst dat op buiten.",
    ),
    SettingDef(
        "humidity_max_diff", SettingGroup.OUTDOOR_SCORE, 15.0, 1, 50, 0.5, "%-punt", "Vochtmarge",
        "Scheelt de gemeten luchtvochtigheid hooguit zoveel met het weer, dan wijst dat op buiten.",
    ),
    SettingDef(
        "weight_sats", SettingGroup.OUTDOOR_SCORE, 0.35, 0, 1, 0.05, "", "Gewicht satellieten",
        "Hoe zwaar de satellieten meetellen in de buiten-score.",
    ),
    SettingDef(
        "weight_wifi", SettingGroup.OUTDOOR_SCORE, 0.35, 0, 1, 0.05, "", "Gewicht wifi",
        "Hoe zwaar de thuis-wifi meetelt in de buiten-score.",
    ),
    SettingDef(
        "weight_temp", SettingGroup.OUTDOOR_SCORE, 0.2, 0, 1, 0.05, "", "Gewicht temperatuur",
        "Hoe zwaar de temperatuur meetelt in de buiten-score.",
    ),
    SettingDef(
        "weight_humidity", SettingGroup.OUTDOOR_SCORE, 0.1, 0, 1, 0.05, "", "Gewicht luchtvochtigheid",
        "Hoe zwaar de luchtvochtigheid meetelt in de buiten-score.",
    ),
    SettingDef(
        "outdoor_threshold", SettingGroup.OUTDOOR_SCORE, 0.5, 0.05, 1, 0.05, "", "Buiten vanaf",
        "Een minuut met minstens deze buiten-score telt als buiten.",
    ),
    # --- Outings ---
    SettingDef(
        "outing_close_indoor_minutes", SettingGroup.OUTINGS, 5, 1, 60, 1, "min", "Sluiten na binnenminuten",
        "Na zoveel binnenminuten op rij is een rondje afgelopen.",
    ),
    SettingDef(
        "max_gap_minutes", SettingGroup.OUTINGS, 2, 0, 30, 1, "min", "Gat dat erbij hoort",
        "Zoveel binnenminuten tussen twee buitenminuten horen nog bij hetzelfde rondje.",
    ),
    SettingDef(
        "min_outdoor_minutes", SettingGroup.OUTINGS, 2, 1, 30, 1, "min", "Kortste rondje",
        "Een rondje telt pas mee met minstens zoveel buitenminuten.",
    ),
    SettingDef(
        "receiving_idle_minutes", SettingGroup.OUTINGS, 10, 1, 120, 1, "min", "Stilte tot sluiten",
        "Komt er zolang geen logstuk binnen, dan wordt het rondje afgesloten met wat er is.",
    ),
    # --- Runs ---
    SettingDef(
        "run_tolerance_s", SettingGroup.RUNS, 2, 0, 20, 1, "s", "Marge op de duur",
        "Een renstuk telt mee als het hooguit zoveel seconden korter is dan gevraagd.",
    ),
    SettingDef(
        "max_gap_seconds", SettingGroup.RUNS, 2, 0, 20, 1, "s", "Gaten binnen een renstuk",
        "Zoveel seconden iets anders binnen een renstuk of stilstuk horen er nog bij.",
    ),
    # --- Energy ---
    SettingDef(
        "start_comm_energy", SettingGroup.ENERGY, 5, 0, 100, 1, "%", "Startenergie",
        "De communicatie-energie bij het koppelen en na opnieuw beginnen.",
    ),
    SettingDef(
        "onboarding_quest_reward", SettingGroup.ENERGY, 30, 1, 100, 1, "%", "Eerste opdracht",
        "De energie voor de eerste opdracht na het koppelen.",
    ),
    SettingDef(
        "series_reward_1", SettingGroup.ENERGY, 25, 1, 100, 1, "%", "Reeks stap 1 (10 min buiten)",
        "De energie voor de eerste opdracht van de reeks na het eerste contact.",
    ),
    SettingDef(
        "series_reward_2", SettingGroup.ENERGY, 15, 1, 100, 1, "%", "Reeks stap 2 (30 tellen stil)",
        "De energie voor de tweede opdracht van de reeks.",
    ),
    SettingDef(
        "series_reward_3", SettingGroup.ENERGY, 25, 1, 100, 1, "%", "Reeks stap 3 (4 keer rennen)",
        "De energie voor de derde opdracht van de reeks.",
    ),
    SettingDef(
        "first_contact_energy", SettingGroup.ENERGY, 35, 1, 100, 1, "%", "Grens voor het eerste contact",
        "Komt de energie voor het eerst op of boven deze grens, dan maakt het maatje contact.",
    ),
)  # fmt: skip

SETTING_DEFS_BY_KEY: dict[str, SettingDef] = {definition.key: definition for definition in SETTING_DEFS}


@dataclass(frozen=True)
class GameSettingsValues:
    """One complete set of game setting values (the field names are the keys of SETTING_DEFS)."""

    sats_full: int
    sats_half: int
    wifi_weak_dbm: int
    temp_max_diff_c: float
    humidity_max_diff: float
    weight_sats: float
    weight_wifi: float
    weight_temp: float
    weight_humidity: float
    outdoor_threshold: float
    outing_close_indoor_minutes: int
    max_gap_minutes: int
    min_outdoor_minutes: int
    receiving_idle_minutes: int
    run_tolerance_s: int
    max_gap_seconds: int
    start_comm_energy: int
    onboarding_quest_reward: int
    series_reward_1: int
    series_reward_2: int
    series_reward_3: int
    first_contact_energy: int

    @classmethod
    def defaults(cls) -> "GameSettingsValues":
        return cls.from_values({})

    @classmethod
    def from_values(cls, values: dict[str, Any]) -> "GameSettingsValues":
        """The stored values; a missing key gets its default, an unknown key is ignored."""
        chosen: dict[str, Any] = {}
        for definition in SETTING_DEFS:
            value = values.get(definition.key, definition.default)
            chosen[definition.key] = int(value) if definition.is_int else float(value)
        return cls(**chosen)

    def as_dict(self) -> dict[str, int | float]:
        return asdict(self)

    @property
    def series_rewards(self) -> tuple[int, int, int]:
        """The rewards of the steps of the series after the first contact (ONBOARDING_SERIES), in order."""
        return (self.series_reward_1, self.series_reward_2, self.series_reward_3)


DEFAULT_SETTINGS = GameSettingsValues.defaults()

assert {f.name for f in fields(GameSettingsValues)} == set(SETTING_DEFS_BY_KEY), "defs and values differ"


async def active_settings(db: AsyncSession) -> tuple[int, GameSettingsValues]:
    """The active version and its values; (0, the defaults) without an active row."""
    row = await db.scalar(select(GameSettings).where(GameSettings.is_active.is_(True)).limit(1))
    if row is None:
        return 0, DEFAULT_SETTINGS
    return row.version, GameSettingsValues.from_values(row.values)
