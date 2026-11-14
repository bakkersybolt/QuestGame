"""The game settings in versions (sprint 6b, plak 34-35): read, list, save, restore, preview, recalculate.

Rules (09-metingen.md, build plan sprint 6b):
- A version is never changed or deleted; exactly one is active (saving takes a transaction lock).
- A preview stores nothing: it measures and assesses in memory and rolls back whatever happened.
- `recalculate: all` evaluates every closed outing again (`evaluate_outing(first_time=False)`): never the
  energy or the quests. Outings still `receiving` are skipped and counted. Then the outdoor score of the
  sensor minutes (`sensor_minutes.rescore`).
"""

from collections.abc import Mapping
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.game_settings import GameSettings
from app.models.outing import Outing, OutingResult, OutingStatus
from app.models.quest import Quest
from app.schemas.game_settings import (
    GameSettingChange,
    GameSettingRead,
    GameSettingsPreviewRead,
    GameSettingsRead,
    GameSettingsSaved,
    GameSettingsVersionRead,
    OutingCalculation,
    PreviewOuting,
    Recalculate,
)
from app.schemas.outing import Requirement
from app.services import evaluation, sensor_minutes
from app.services.game_settings_defs import SETTING_DEFS, GameSettingsValues, active_settings
from app.services.outings import measure_outing

if TYPE_CHECKING:
    from app.iot.service import IotService

# Key of the transaction-level advisory lock around saving a version (PostgreSQL)
_SAVE_LOCK_KEY = 60_340_035


class VersionNotFound(LookupError):
    """The version to restore does not exist."""


async def read_settings(db: AsyncSession) -> GameSettingsRead:
    version, values = await active_settings(db)
    row = await _row(db, version) if version else None
    chosen = values.as_dict()
    return GameSettingsRead(
        version=version,
        note=row.note if row else None,
        created_at=row.created_at if row else None,
        settings=[
            GameSettingRead(
                key=d.key, group=d.group, value=chosen[d.key], default=d.default, min=d.min, max=d.max,
                step=d.step, unit=d.unit, label=d.label, help=d.help,
            )
            for d in SETTING_DEFS
        ],
    )  # fmt: skip


def _changes(before: GameSettingsValues, after: GameSettingsValues) -> list[GameSettingChange]:
    old, new = before.as_dict(), after.as_dict()
    return [
        GameSettingChange(key=d.key, before=old[d.key], after=new[d.key])
        for d in SETTING_DEFS
        if old[d.key] != new[d.key]
    ]


async def list_versions(db: AsyncSession) -> list[GameSettingsVersionRead]:
    """All versions, newest first; changes compared with the version before (the defaults for the first)."""
    rows = (await db.scalars(select(GameSettings).order_by(GameSettings.version))).all()
    result: list[GameSettingsVersionRead] = []
    previous = GameSettingsValues.defaults()
    for row in rows:
        values = GameSettingsValues.from_values(row.values)
        result.append(
            GameSettingsVersionRead(
                version=row.version,
                note=row.note,
                created_at=row.created_at,
                is_active=row.is_active,
                changes=_changes(previous, values),
            )
        )
        previous = values
    return result[::-1]


async def _row(db: AsyncSession, version: int) -> GameSettings | None:
    return await db.scalar(select(GameSettings).where(GameSettings.version == version))


async def _store_version(db: AsyncSession, values: GameSettingsValues, note: str | None) -> int:
    """A new active version (commits). The lock keeps two saves from both becoming active."""
    if db.bind.dialect.name == "postgresql":
        await db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": _SAVE_LOCK_KEY})
    for active in await db.scalars(select(GameSettings).where(GameSettings.is_active.is_(True))):
        active.is_active = False
    await db.flush()
    version = (await db.scalar(select(func.max(GameSettings.version))) or 0) + 1
    db.add(GameSettings(version=version, values=values.as_dict(), note=note, is_active=True))
    await db.commit()
    return version


async def recalculate_all(
    db: AsyncSession, iot: "IotService", version: int, values: GameSettingsValues
) -> tuple[int, int]:
    """Every closed outing again with `values` (not the energy or quests), then the sensor minutes.
    Returns (recalculated, skipped_receiving)."""
    outings = (await db.scalars(select(Outing).order_by(Outing.started_at))).all()
    recalculated = skipped = 0
    for outing in outings:
        if outing.status == OutingStatus.RECEIVING:
            skipped += 1
            continue
        measurement = await measure_outing(db, outing, values)
        await evaluation.evaluate_outing(
            db, iot, outing, measurement, first_time=False, game_settings=(version, values)
        )
        recalculated += 1
    await sensor_minutes.rescore(db, values)
    await db.commit()
    return recalculated, skipped


async def save(
    db: AsyncSession,
    iot: "IotService",
    chosen: Mapping[str, Any],
    note: str | None,
    recalculate: Recalculate,
) -> GameSettingsSaved:
    values = GameSettingsValues.from_values(dict(chosen))
    version = await _store_version(db, values, note)
    recalculated = skipped = 0
    if recalculate == Recalculate.ALL:
        recalculated, skipped = await recalculate_all(db, iot, version, values)
    return GameSettingsSaved(version=version, recalculated=recalculated, skipped_receiving=skipped)


async def restore(db: AsyncSession, version: int) -> GameSettingsSaved:
    """The values of `version` as a new active version (only new outings use it)."""
    row = await _row(db, version)
    if row is None:
        raise VersionNotFound(version)
    note = f"Versie {version} teruggezet"
    new_version = await _store_version(db, GameSettingsValues.from_values(row.values), note)
    return GameSettingsSaved(version=new_version, recalculated=0, skipped_receiving=0)


def _counted_runs(details: list[dict[str, Any]], all_runs: int) -> int:
    """The runs that count for the quest (run_intervals); otherwise all run stretches."""
    for detail in details:
        if detail.get("requirement") == Requirement.RUNS and detail.get("measured") is not None:
            return int(detail["measured"])
    return all_runs


async def preview(
    db: AsyncSession, chosen: Mapping[str, Any], since: datetime | None, until: datetime | None
) -> GameSettingsPreviewRead:
    """Every closed outing (in [since, until)) old against new with `chosen`. Stores nothing, also not when
    it fails halfway: the session is rolled back."""
    values = GameSettingsValues.from_values(dict(chosen))
    query = select(Outing, OutingResult).join(OutingResult, OutingResult.outing_id == Outing.id, isouter=True)
    if since is not None:
        query = query.where(Outing.started_at >= since)
    if until is not None:
        query = query.where(Outing.started_at < until)
    try:
        rows = (await db.execute(query)).all()
        found: list[PreviewOuting] = []
        skipped = 0
        for outing, result in rows:
            if outing.status == OutingStatus.RECEIVING:
                skipped += 1
                continue
            quest = await db.get(Quest, outing.quest_id) if outing.quest_id is not None else None
            measurement = await measure_outing(db, outing, values)
            assessment = (
                evaluation.assess(quest.quest_type, quest.params, measurement, values) if quest else None
            )
            new_details = [d.model_dump(mode="json") for d in assessment.details] if assessment else []
            new = OutingCalculation(
                outdoor_seconds=measurement.outdoor_seconds,
                runs=_counted_runs(new_details, len(measurement.runs)),
                fraction=round(assessment.fraction, evaluation.FRACTION_DECIMALS) if assessment else None,
                passed=assessment.fraction >= 1 if assessment else None,
            )
            old = (
                OutingCalculation(
                    outdoor_seconds=result.outdoor_seconds,
                    runs=_counted_runs(result.details, len(result.runs)),
                    fraction=result.fraction,
                    passed=result.passed,
                )
                if result is not None
                else OutingCalculation(outdoor_seconds=0, runs=0, fraction=None, passed=None)
            )
            found.append(
                PreviewOuting(
                    outing_id=outing.id,
                    started_at=outing.started_at,
                    quest_type=quest.quest_type if quest else None,
                    old=old,
                    new=new,
                    passed_changed=old.passed != new.passed,
                )
            )
    finally:
        await db.rollback()
    found.sort(key=lambda p: p.started_at, reverse=True)
    found.sort(key=lambda p: not p.passed_changed)
    return GameSettingsPreviewRead(outings=found, skipped_receiving=skipped)
