"""Evaluating an outing (track B, sprint 6): the quest per type, energy in proportion, follow-up, the series
after the first contact, the first contact itself and 100%.

Track A calls `evaluate_outing` from `close_outing` (first_time=True) and from POST /outings/{id}/evaluate
(first_time=False). Rules: build plan sprint 6, Besluiten ("Beoordeling per questtype", "Reeks", "Eerste
contact").

- The quest is the one that was open when the outing started (`outing.quest_id`); without one the result has
  `passed`/`fraction` null, no details and no energy.
- Energy, quest transitions, the series, the first contact and 100% happen only at the first evaluation and
  only while that quest is still `open`, so a second call changes nothing (idempotent).
- Energy = reward x fraction rounded half up, at most up to 100. A partial result keeps at least 1 energy for
  the follow-up quest, which gets the rest of the reward.
"""

import logging
import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.guardian import GuardianElement
from app.models.message import Message, MessageKind
from app.models.outing import Outing, OutingResult, OutingStatus
from app.models.player import Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.schemas.outing import OutingMeasurement, Requirement, RequirementResult
from app.services.console import GUARDIAN_NAMES, root_quest
from app.services.console_events import notify_console
from app.services.first_contact import crosses_first_contact, send_contact_signal, write_first_contact
from app.services.onboarding import mode_for_energy
from app.services.quest_catalog import (
    FIRST_CONTACT_ENERGY,
    FULLY_CHARGED_CLARITY,
    FULLY_CHARGED_TEMPLATE,
    MAX_COMM_ENERGY,
    ONBOARDING_SERIES,
    BeOutsideParams,
    QuestType,
    follow_up_instruction,
    fully_charged_text,
    series_step,
    validate_params,
)

if TYPE_CHECKING:
    # Only for the type: app.iot.service imports app.iot.handlers, which reaches this module through the log
    # sync (handlers -> log_sync -> outings -> evaluation); a module-level import would be circular
    from app.iot.service import IotService

logger = logging.getLogger(__name__)

# A run counts for run_intervals when it lasts at least `seconds` minus this (build plan, "Renstuk")
RUN_TOLERANCE_S = 2
FRACTION_DECIMALS = 4
# A be_outside follow-up asks at least this (BeOutsideParams: minutes >= 5)
FOLLOW_UP_MIN_OUTSIDE_MINUTES = BeOutsideParams.model_fields["minutes"].metadata[0].ge


@dataclass(frozen=True)
class Assessment:
    """The evaluation of one quest against one measurement."""

    details: list[RequirementResult]
    fraction: float
    # What a follow-up quest asks for the missing part (None when nothing is missing or the type is all or
    # nothing)
    follow_up_params: dict[str, Any] | None


def _assess_run_intervals(params: Mapping[str, Any], measurement: OutingMeasurement) -> Assessment:
    runs, seconds = int(params["runs"]), int(params["seconds"])
    valid = sum(1 for run in measurement.runs if run.duration_s >= seconds - RUN_TOLERANCE_S)
    fraction = min(valid, runs) / runs
    missing = runs - min(valid, runs)
    return Assessment(
        details=[
            RequirementResult(requirement=Requirement.RUNS, asked=runs, measured=valid, met=valid >= runs)
        ],
        fraction=fraction,
        follow_up_params={"runs": missing, "seconds": seconds} if 0 < missing < runs else None,
    )


def _assess_stand_still(params: Mapping[str, Any], measurement: OutingMeasurement) -> Assessment:
    seconds = int(params["seconds"])
    met = measurement.longest_still_s >= seconds
    detail = RequirementResult(
        requirement=Requirement.STILL_SECONDS, asked=seconds, measured=measurement.longest_still_s, met=met
    )
    return Assessment(details=[detail], fraction=1.0 if met else 0.0, follow_up_params=None)


def _assess_be_outside(params: Mapping[str, Any], measurement: OutingMeasurement) -> Assessment:
    asked = int(params["minutes"]) * 60
    measured = measurement.outdoor_seconds
    fraction = min(1.0, measured / asked)
    follow_up = None
    if 0 < fraction < 1:
        # The missing part in whole minutes, but never less than the catalog allows (5 minutes)
        minutes = max(FOLLOW_UP_MIN_OUTSIDE_MINUTES, math.ceil((asked - measured) / 60))
        follow_up = {"minutes": minutes}
    detail = RequirementResult(
        requirement=Requirement.OUTDOOR_SECONDS, asked=asked, measured=measured, met=measured >= asked
    )
    return Assessment(details=[detail], fraction=fraction, follow_up_params=follow_up)


def _assess_go_to_place(params: Mapping[str, Any], measurement: OutingMeasurement) -> Assessment:
    radius = int(params.get("radius_m", 0))
    distance = measurement.min_target_distance_m
    met = distance is not None and distance <= radius
    detail = RequirementResult(
        requirement=Requirement.TARGET_DISTANCE_M, asked=radius, measured=distance, met=met
    )
    return Assessment(details=[detail], fraction=1.0 if met else 0.0, follow_up_params=None)


_ASSESSORS = {
    QuestType.RUN_INTERVALS: _assess_run_intervals,
    QuestType.STAND_STILL: _assess_stand_still,
    QuestType.BE_OUTSIDE: _assess_be_outside,
    QuestType.GO_TO_PLACE: _assess_go_to_place,
}


def assess(quest_type: str, params: Mapping[str, Any], measurement: OutingMeasurement) -> Assessment:
    """The details, the fraction (0-1) and what a follow-up would ask, per quest type (the table in the build
    plan). ValueError for a type that is not in the catalog."""
    try:
        assessor = _ASSESSORS[QuestType(quest_type)]
    except ValueError as error:
        raise ValueError(f"Onbekend questtype '{quest_type}'") from error
    return assessor(params, measurement)


def energy_for(reward: int, fraction: float) -> int:
    """`round(reward x fraction)`, half up (12.5 -> 13, not Python's 12). A partial result (0 < fraction < 1)
    gets at most reward - 1, so the follow-up always has something left to give."""
    energy = math.floor(reward * fraction + 0.5)
    if 0 < fraction < 1:
        energy = min(energy, reward - 1)
    return max(0, energy)


# --- The series after the first contact --------------------------------------------------------------------


async def series_position(db: AsyncSession, quest: Quest) -> int | None:
    """Where `quest` (or the quest it follows up) stands in the onboarding: 0 for the first quest, 1-3 for a
    step of ONBOARDING_SERIES, None for any other quest (e.g. a test quest)."""
    root = await root_quest(db, quest)
    if root.source != QuestSource.ONBOARDING:
        return None
    step = series_step(root.quest_type, root.params)
    return step if step is not None else 0


async def _next_series_quest(db: AsyncSession, player: Player, completed: Quest) -> Quest | None:
    """The next step of the series after `completed` (the first quest, a series step or a follow-up of one),
    unless that step already exists for this player; None after the last step or for another quest."""
    position = await series_position(db, completed)
    if position is None or position >= len(ONBOARDING_SERIES):
        return None
    number = position + 1
    step = ONBOARDING_SERIES[number - 1]
    existing = await db.scalars(
        select(Quest).where(
            Quest.player_id == player.id,
            Quest.source == QuestSource.ONBOARDING,
            Quest.quest_type == step.quest_type,
            Quest.status != QuestStatus.CANCELLED,
        )
    )
    if any(series_step(q.quest_type, q.params) == number for q in existing):
        return None
    return Quest(
        player_id=player.id,
        source=QuestSource.ONBOARDING,
        quest_type=step.quest_type,
        params=validate_params(step.quest_type, dict(step.params)),
        instruction=step.instruction,
        energy_reward=step.energy_reward,
        status=QuestStatus.OPEN,
    )


def _follow_up_quest(quest: Quest, params: dict[str, Any], reward: int) -> Quest:
    return Quest(
        player_id=quest.player_id,
        source=QuestSource.FOLLOW_UP,
        parent_quest_id=quest.id,
        quest_type=quest.quest_type,
        params=validate_params(quest.quest_type, params),
        place_id=quest.place_id,
        instruction=follow_up_instruction(quest.quest_type, params),
        energy_reward=reward,
        status=QuestStatus.OPEN,
    )


async def _write_fully_charged(db: AsyncSession, player: Player, now: datetime) -> bool:
    """The clear message of the buddy at 100% (once per player, via its template_key)."""
    if player.buddy_element is None:
        return False
    exists = await db.scalar(
        select(Message.id).where(
            Message.player_id == player.id, Message.template_key == FULLY_CHARGED_TEMPLATE
        )
    )
    if exists is not None:
        return False
    element = GuardianElement(player.buddy_element)
    db.add(
        Message(
            player_id=player.id,
            guardian_element=element,
            kind=MessageKind.TEXT,
            template_key=FULLY_CHARGED_TEMPLATE,
            text=fully_charged_text(GUARDIAN_NAMES[element]),
            clarity=FULLY_CHARGED_CLARITY,
            created_at=now,
        )
    )
    return True


# --- The evaluation ----------------------------------------------------------------------------------------


@dataclass
class _Effects:
    """What happened at the first evaluation and still needs a publish after the commit."""

    player: Player | None = None
    energy_changed: bool = False
    first_contact: bool = False


async def _lock_player(db: AsyncSession, player_id: int) -> Player | None:
    return await db.scalar(
        select(Player)
        .where(Player.id == player_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def _apply_first_time(
    db: AsyncSession, quest: Quest, assessment: Assessment, now: datetime
) -> tuple[int, _Effects]:
    """Energy, quest status, follow-up or next series step, first contact and 100%, in the open transaction.
    Returns the energy gained and what to publish after the commit."""
    effects = _Effects()
    if assessment.fraction <= 0:
        # Not done at all: the quest stays open, no energy (never the same quest again: falen-besluit)
        return 0, effects
    player = await _lock_player(db, quest.player_id)
    if player is None:
        return 0, effects
    effects.player = player
    earned = energy_for(quest.energy_reward, assessment.fraction)
    before = player.comm_energy
    gained = max(0, min(earned, MAX_COMM_ENERGY - before))
    player.comm_energy = before + gained
    effects.energy_changed = gained > 0

    if assessment.fraction >= 1:
        quest.status = QuestStatus.COMPLETED
    else:
        quest.status = QuestStatus.PARTIAL
        if assessment.follow_up_params is not None:
            db.add(_follow_up_quest(quest, assessment.follow_up_params, quest.energy_reward - earned))
        else:
            logger.warning("Quest %s deels gehaald zonder vervolgopdracht (%s)", quest.id, quest.quest_type)

    if crosses_first_contact(before, player.comm_energy):
        effects.first_contact = await write_first_contact(db, player, now)

    if player.comm_energy >= MAX_COMM_ENERGY:
        await _write_fully_charged(db, player, now)
    elif quest.status == QuestStatus.COMPLETED and player.comm_energy >= FIRST_CONTACT_ENERGY:
        next_quest = await _next_series_quest(db, player, quest)
        if next_quest is not None:
            db.add(next_quest)

    if effects.energy_changed:
        for device in await db.scalars(select(Device).where(Device.player_id == player.id)):
            device.mode = mode_for_energy(player.comm_energy)
    return gained, effects


async def _publish(db: AsyncSession, iot: "IotService", effects: _Effects) -> None:
    """After the commit: the signal of the first contact, and mode and compass of the linked communicator(s).
    Never raises for a broker that is down (the publish functions log a warning)."""
    # Imported here: see the TYPE_CHECKING import at the top (circular through app.iot.handlers)
    from app.iot.service import publish_compass, publish_mode

    player = effects.player
    if player is None:
        return
    if effects.first_contact:
        await send_contact_signal(db, iot, player)
    devices = (
        await db.scalars(select(Device).where(Device.player_id == player.id).order_by(Device.device_id))
    ).all()
    for device in devices:
        if effects.energy_changed:
            await publish_mode(iot.broker, device)
        # The open quest changed (done, follow-up, next step): its target may have moved
        await publish_compass(iot.broker, db, device)


async def evaluate_outing(
    db: AsyncSession,
    iot: "IotService",
    outing: Outing,
    measurement: OutingMeasurement,
    *,
    first_time: bool,
) -> OutingResult:
    """Writes the OutingResult of `outing` from `measurement` and sets the outing to `evaluated`. Commits.

    first_time=True: also the energy, the quest status, a follow-up or the next step of the series, the
    first contact and 100% (once each), then publishes mode, compass, the signal and the console.
    first_time=False (a recalculation): only the measurement, the details, `fraction` and `passed`; energy,
    quests and messages stay as they are.
    """
    now = datetime.now(UTC)
    quest = await db.get(Quest, outing.quest_id) if outing.quest_id is not None else None
    assessment = assess(quest.quest_type, quest.params, measurement) if quest is not None else None

    result = await db.scalar(select(OutingResult).where(OutingResult.outing_id == outing.id))
    if result is None:
        result = OutingResult(outing_id=outing.id, energy_gained=0)
        db.add(result)
    result.outdoor_seconds = measurement.outdoor_seconds
    result.steps = measurement.steps
    result.runs = [run.model_dump(mode="json") for run in measurement.runs]
    result.timeline = [minute.model_dump(mode="json") for minute in measurement.timeline]
    result.weather_used = measurement.weather_used
    if assessment is None:
        result.details, result.fraction, result.passed = [], None, None
    else:
        result.details = [detail.model_dump(mode="json") for detail in assessment.details]
        result.fraction = round(assessment.fraction, FRACTION_DECIMALS)
        result.passed = assessment.fraction >= 1

    effects = _Effects()
    if first_time and quest is not None and assessment is not None and quest.status == QuestStatus.OPEN:
        result.energy_gained, effects = await _apply_first_time(db, quest, assessment, now)

    outing.status = OutingStatus.EVALUATED
    # The console of the player shows the outcome (also without a quest: the log is in)
    player_id = quest.player_id if quest is not None else await _device_player_id(db, outing)
    await db.commit()
    await db.refresh(result)
    if first_time:
        await _publish(db, iot, effects)
        if player_id is not None:
            await notify_console(player_id)
    return result


async def _device_player_id(db: AsyncSession, outing: Outing) -> int | None:
    return await db.scalar(select(Device.player_id).where(Device.id == outing.device_pk))
