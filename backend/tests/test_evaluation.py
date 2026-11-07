"""Evaluating an outing (`evaluate_outing`, sprint 6 track B): per quest type, energy in proportion, the
follow-up, the first contact, the series to 100% and a recalculation without energy."""

import logging
from typing import Any

import pytest
from sqlalchemy import select

from app.iot import contract
from app.models.device import Device, DeviceMode
from app.models.guardian import Guardian, GuardianElement
from app.models.message import Message, MessageKind
from app.models.outing import Outing, OutingStatus
from app.models.player import Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.schemas.outing import OutingMeasurement
from app.services.console import build_console_read
from app.services.console_events import console_listener
from app.services.evaluation import assess, energy_for, evaluate_outing
from app.services.quest_catalog import (
    FIRST_CONTACT_TEMPLATE,
    FIRST_CONTACT_VIDEO_TEMPLATE,
    FULLY_CHARGED_TEMPLATE,
    ONBOARDING_SERIES,
    QuestType,
)
from tests.factories import load_expected_outings, make_linked_player, make_outing, make_place, make_play_area

# --- Helpers ----------------------------------------------------------------------------------------------


def measurement(
    *,
    outdoor_seconds: int = 300,
    steps: int = 500,
    runs: list[tuple[int, int]] | None = None,
    min_target_distance_m: int | None = None,
    longest_still_s: int = 0,
    weather_used: bool = True,
) -> OutingMeasurement:
    """A measurement with one timeline minute per outdoor minute; `runs` as (start_s, duration_s)."""
    minutes = max(1, outdoor_seconds // 60)
    return OutingMeasurement(
        outdoor_seconds=outdoor_seconds,
        steps=steps,
        runs=[{"start_s": start, "duration_s": duration} for start, duration in runs or []],
        min_target_distance_m=min_target_distance_m,
        longest_still_s=longest_still_s,
        timeline=[
            {"minute": m, "activity": {"s": 10, "w": 50, "r": 0}, "outdoor_score": 1.0}
            for m in range(minutes)
        ],
        weather_used=weather_used,
    )


def measurement_of(scenario: str) -> OutingMeasurement:
    """The measurement track A derives from a log fixture (expected.json)."""
    expected = load_expected_outings()[scenario]["outings"][0]
    return measurement(
        outdoor_seconds=expected["outdoor_seconds"],
        steps=expected["steps"],
        runs=[(run["start_s"], run["duration_s"]) for run in expected["runs"]],
        min_target_distance_m=expected["min_target_distance_m"],
    )


async def open_quest(db, player: Player) -> Quest | None:
    return await db.scalar(
        select(Quest).where(Quest.player_id == player.id, Quest.status == QuestStatus.OPEN).order_by(Quest.id)
    )


async def give_quest(db, player: Player, quest_type: str, params: dict[str, Any], reward: int) -> Quest:
    """Replaces the open quest of the player by this one (source onboarding)."""
    current = await open_quest(db, player)
    if current is not None:
        current.status = QuestStatus.CANCELLED
    quest = Quest(
        player_id=player.id,
        source=QuestSource.ONBOARDING,
        quest_type=quest_type,
        params=params,
        instruction="Test",
        energy_reward=reward,
        status=QuestStatus.OPEN,
    )
    db.add(quest)
    await db.commit()
    await db.refresh(quest)
    return quest


async def run(db, iot, device: Device, quest: Quest | None, m: OutingMeasurement, first_time: bool = True):
    """A closed outing of `device` for `quest`, evaluated."""
    outing = await make_outing(db, device, quest=quest, status=OutingStatus.CLOSED, result=None)
    result = await evaluate_outing(db, iot, outing, m, first_time=first_time)
    return outing, result


async def energy(db, player: Player) -> int:
    await db.refresh(player)
    return player.comm_energy


async def templates(db, player: Player) -> list[str | None]:
    rows = await db.scalars(select(Message).where(Message.player_id == player.id).order_by(Message.id))
    return [row.template_key for row in rows]


def signals(iot) -> list[tuple[str, dict[str, Any]]]:
    return [
        (device_id, cmd.args) for device_id, cmd in iot.broker.commands if cmd.name == contract.CMD_SIGNAL
    ]


@pytest.fixture
async def linked(db):
    """The player right after linking (energy 5, buddy wind, comm-1 online, low_energy, first quest open)."""
    return await make_linked_player(db)


# --- Per quest type ---------------------------------------------------------------------------------------


async def test_first_quest_fully_done_gives_30_and_the_first_contact(db, iot, linked):
    player, device = linked
    quest = await open_quest(db, player)
    outing, result = await run(db, iot, device, quest, measurement_of("afternoon"))

    assert result.passed is True
    assert result.fraction == 1.0
    assert result.energy_gained == 30
    assert result.details == [{"requirement": "runs", "asked": 3, "measured": 3, "met": True}]
    assert result.runs == [
        {"start_s": 125, "duration_s": 22},
        {"start_s": 320, "duration_s": 22},
        {"start_s": 530, "duration_s": 22},
    ]
    assert len(result.timeline) == 12
    assert result.weather_used is True
    await db.refresh(outing)
    assert outing.status == OutingStatus.EVALUATED
    await db.refresh(quest)
    assert quest.status == QuestStatus.COMPLETED
    assert await energy(db, player) == 35
    assert FIRST_CONTACT_TEMPLATE in await templates(db, player)
    # The next step of the series is open
    step_1 = await open_quest(db, player)
    assert (step_1.quest_type, step_1.params, step_1.energy_reward) == ("be_outside", {"minutes": 10}, 25)
    assert step_1.source == QuestSource.ONBOARDING
    assert step_1.instruction == ONBOARDING_SERIES[0].instruction


@pytest.mark.parametrize(
    ("durations", "valid"),
    [([22, 22, 22], 3), ([18, 25, 15], 2), ([17, 17, 17], 0), ([40, 19], 2)],
)
def test_run_intervals_counts_runs_of_at_least_seconds_minus_2(durations, valid):
    m = measurement(runs=[(i * 100, d) for i, d in enumerate(durations)])
    assessment = assess(QuestType.RUN_INTERVALS, {"runs": 3, "seconds": 20}, m)
    assert assessment.details[0].measured == valid
    assert assessment.fraction == pytest.approx(valid / 3)


def test_more_runs_than_asked_is_still_one():
    m = measurement(runs=[(0, 20)] * 5)
    assert assess(QuestType.RUN_INTERVALS, {"runs": 3, "seconds": 20}, m).fraction == 1.0


@pytest.mark.parametrize(("longest", "met"), [(30, True), (45, True), (29, False)])
def test_stand_still_is_all_or_nothing(longest, met):
    assessment = assess(QuestType.STAND_STILL, {"seconds": 30}, measurement(longest_still_s=longest))
    assert assessment.details[0].model_dump(mode="json") == {
        "requirement": "still_seconds",
        "asked": 30,
        "measured": longest,
        "met": met,
    }
    assert assessment.fraction == (1.0 if met else 0.0)
    assert assessment.follow_up_params is None


@pytest.mark.parametrize(
    ("outdoor", "fraction", "follow_up"),
    [
        (600, 1.0, None),
        (900, 1.0, None),
        (420, 0.7, {"minutes": 5}),
        (60, 0.1, {"minutes": 9}),
        (0, 0.0, None),
    ],
)
def test_be_outside_in_proportion_with_a_follow_up_of_at_least_5_minutes(outdoor, fraction, follow_up):
    assessment = assess(QuestType.BE_OUTSIDE, {"minutes": 10}, measurement(outdoor_seconds=outdoor))
    assert assessment.details[0].requirement == "outdoor_seconds"
    assert assessment.details[0].asked == 600
    assert assessment.details[0].measured == outdoor
    assert assessment.fraction == pytest.approx(fraction)
    assert assessment.follow_up_params == follow_up


@pytest.mark.parametrize(("distance", "met"), [(6, True), (10, True), (11, False), (None, False)])
def test_go_to_place_is_the_smallest_distance_within_the_radius(distance, met):
    assessment = assess(
        QuestType.GO_TO_PLACE, {"place_id": 1, "radius_m": 10}, measurement(min_target_distance_m=distance)
    )
    assert assessment.details[0].model_dump(mode="json") == {
        "requirement": "target_distance_m",
        "asked": 10,
        "measured": distance,
        "met": met,
    }
    assert assessment.fraction == (1.0 if met else 0.0)


def test_unknown_quest_type_is_a_value_error():
    with pytest.raises(ValueError, match="Onbekend questtype"):
        assess("fly", {}, measurement())


@pytest.mark.parametrize(
    ("reward", "fraction", "expected"),
    [(30, 1.0, 30), (30, 2 / 3, 20), (25, 0.7, 18), (25, 0.5, 13), (30, 0.0, 0), (10, 0.96, 9), (1, 0.5, 0)],
)
def test_energy_is_rounded_half_up_and_a_partial_leaves_something(reward, fraction, expected):
    assert energy_for(reward, fraction) == expected


async def test_go_to_place_quest_done(db, iot, linked):
    player, device = linked
    place = await make_place(db, await make_play_area(db))
    quest = await give_quest(db, player, QuestType.GO_TO_PLACE, {"place_id": place.id, "radius_m": 10}, 10)
    _, result = await run(db, iot, device, quest, measurement_of("go_to_place"))
    assert result.passed is True
    assert result.energy_gained == 10
    assert await energy(db, player) == 15
    await db.refresh(quest)
    assert quest.status == QuestStatus.COMPLETED


async def test_stand_still_not_done_keeps_the_quest_open_without_energy(db, iot, linked):
    player, device = linked
    quest = await give_quest(db, player, QuestType.STAND_STILL, {"seconds": 30}, 15)
    _, result = await run(db, iot, device, quest, measurement(longest_still_s=12))
    assert result.passed is False
    assert result.fraction == 0.0
    assert result.energy_gained == 0
    await db.refresh(quest)
    assert quest.status == QuestStatus.OPEN
    assert await energy(db, player) == 5
    # Never the same quest again: no follow-up either
    assert (await open_quest(db, player)).id == quest.id


async def test_be_outside_partly_done_gives_a_follow_up_of_5_minutes(db, iot, linked):
    player, device = linked
    player.comm_energy = 35
    await db.commit()
    quest = await give_quest(db, player, QuestType.BE_OUTSIDE, {"minutes": 10}, 25)
    _, result = await run(db, iot, device, quest, measurement(outdoor_seconds=420))
    assert result.passed is False
    assert result.fraction == pytest.approx(0.7)
    assert result.energy_gained == 18
    await db.refresh(quest)
    assert quest.status == QuestStatus.PARTIAL
    follow_up = await open_quest(db, player)
    assert follow_up.source == QuestSource.FOLLOW_UP
    assert follow_up.parent_quest_id == quest.id
    assert follow_up.params == {"minutes": 5}
    assert follow_up.energy_reward == 7
    assert follow_up.instruction.startswith("Nog 5 minuten buiten!")


# --- Partial -> follow-up -> done, and the first contact ----------------------------------------------------


async def test_partial_then_follow_up_then_first_contact(db, iot, linked):
    player, device = linked
    first = await open_quest(db, player)

    _, result = await run(db, iot, device, first, measurement_of("partial"))
    assert (result.passed, result.energy_gained) == (False, 20)
    assert result.fraction == pytest.approx(0.6667, abs=1e-4)
    assert await energy(db, player) == 25
    await db.refresh(first)
    assert first.status == QuestStatus.PARTIAL
    follow_up = await open_quest(db, player)
    assert follow_up.source == QuestSource.FOLLOW_UP
    assert follow_up.parent_quest_id == first.id
    assert follow_up.params == {"runs": 1, "seconds": 20}
    assert follow_up.energy_reward == 10
    assert follow_up.instruction.startswith("Nog 1 keer rennen!")
    # Below 35: no contact yet
    assert FIRST_CONTACT_TEMPLATE not in await templates(db, player)
    assert signals(iot) == []
    console = await build_console_read(db, player.id)
    assert console.quest.parent_quest_id == first.id
    assert console.series is None

    _, result = await run(db, iot, device, follow_up, measurement_of("one_run"))
    assert (result.passed, result.energy_gained) == (True, 10)
    assert await energy(db, player) == 35
    await db.refresh(follow_up)
    assert follow_up.status == QuestStatus.COMPLETED
    step_1 = await open_quest(db, player)
    assert (step_1.quest_type, step_1.params) == ("be_outside", {"minutes": 10})
    console = await build_console_read(db, player.id)
    assert console.series.model_dump() == {"step": 1, "total": 3}


async def test_first_contact_reveals_the_buddy_with_two_messages_and_a_signal(db, iot, linked):
    player, device = linked
    async with console_listener(player.id) as queue:
        await run(db, iot, device, await open_quest(db, player), measurement_of("afternoon"))
        assert queue.get_nowait() == {"type": "console"}

    wind = await db.scalar(
        select(Guardian).where(Guardian.player_id == player.id, Guardian.element == GuardianElement.WIND)
    )
    assert wind.revealed_at is not None
    assert wind.status == "offline"
    messages = (
        await db.scalars(
            select(Message)
            .where(Message.player_id == player.id, Message.guardian_element == GuardianElement.WIND)
            .order_by(Message.id)
        )
    ).all()
    assert [(m.template_key, m.kind, m.clarity) for m in messages] == [
        (FIRST_CONTACT_VIDEO_TEMPLATE, MessageKind.VIDEO, 0),
        (FIRST_CONTACT_TEMPLATE, MessageKind.TEXT, 45),
    ]
    assert "Wian" in messages[0].text
    # The half message is the newest on #2
    console = await build_console_read(db, player.id)
    assert console.messages[0].template_key == FIRST_CONTACT_TEMPLATE
    assert console.guardians[1].name == "Wian"
    assert signals(iot) == [("comm-1", {"pattern": "contact", "color": "wind"})]
    # 35 is still below 50: the mode stays low_energy, published again
    assert iot.broker.modes() == [("comm-1", DeviceMode.LOW_ENERGY)]


async def test_first_contact_happens_only_once(db, iot, linked):
    player, device = linked
    await run(db, iot, device, await open_quest(db, player), measurement_of("afternoon"))
    # The energy drops below 35 again (e.g. by hand) and crosses it once more
    player.comm_energy = 30
    await db.commit()
    quest = await give_quest(db, player, QuestType.RUN_INTERVALS, {"runs": 1, "seconds": 20}, 10)
    await run(db, iot, device, quest, measurement_of("one_run"))

    assert (await templates(db, player)).count(FIRST_CONTACT_TEMPLATE) == 1
    assert (await templates(db, player)).count(FIRST_CONTACT_VIDEO_TEMPLATE) == 1
    assert len(signals(iot)) == 1


async def test_first_contact_when_the_broker_is_down(db, iot, linked, caplog):
    player, device = linked
    iot.broker.connected = False
    with caplog.at_level(logging.WARNING):
        _, result = await run(db, iot, device, await open_quest(db, player), measurement_of("afternoon"))
    assert result.energy_gained == 30
    assert await energy(db, player) == 35
    assert FIRST_CONTACT_TEMPLATE in await templates(db, player)
    assert "Signaal 'contact'" in caplog.text
    # Once the broker is back, a recalculation does not send it again or add messages
    iot.broker.connected = True
    outing = await db.scalar(select(Outing).order_by(Outing.id.desc()))
    await evaluate_outing(db, iot, outing, measurement_of("afternoon"), first_time=False)
    assert signals(iot) == []
    assert (await templates(db, player)).count(FIRST_CONTACT_TEMPLATE) == 1


async def test_first_contact_with_the_communicator_offline(db, iot, linked, caplog):
    player, device = linked
    device.online = False
    await db.commit()
    with caplog.at_level(logging.WARNING):
        await run(db, iot, device, await open_quest(db, player), measurement_of("afternoon"))
    assert signals(iot) == []
    assert "offline" in caplog.text
    assert FIRST_CONTACT_TEMPLATE in await templates(db, player)


# --- The series to 100% -------------------------------------------------------------------------------------


async def test_the_whole_series_to_100(db, iot, linked):
    player, device = linked
    await run(db, iot, device, await open_quest(db, player), measurement_of("afternoon"))
    assert await energy(db, player) == 35

    step_1 = await open_quest(db, player)
    await run(db, iot, device, step_1, measurement(outdoor_seconds=600))
    assert await energy(db, player) == 60
    await db.refresh(device)
    assert device.mode == DeviceMode.CONNECTED
    assert iot.broker.modes()[-1] == ("comm-1", DeviceMode.CONNECTED)

    step_2 = await open_quest(db, player)
    assert (step_2.quest_type, step_2.params, step_2.energy_reward) == ("stand_still", {"seconds": 30}, 15)
    assert (await build_console_read(db, player.id)).series.step == 2
    await run(db, iot, device, step_2, measurement(longest_still_s=31))
    assert await energy(db, player) == 75

    step_3 = await open_quest(db, player)
    assert (step_3.quest_type, step_3.params, step_3.energy_reward) == (
        "run_intervals",
        {"runs": 4, "seconds": 20},
        25,
    )
    await run(db, iot, device, step_3, measurement(runs=[(0, 20), (60, 21), (120, 19), (180, 25)]))
    assert await energy(db, player) == 100

    assert await open_quest(db, player) is None
    assert (await templates(db, player)).count(FULLY_CHARGED_TEMPLATE) == 1
    fully = await db.scalar(select(Message).where(Message.template_key == FULLY_CHARGED_TEMPLATE))
    assert (fully.clarity, fully.guardian_element, fully.kind) == (100, "wind", "text")
    assert "Wian" in fully.text
    console = await build_console_read(db, player.id)
    assert console.fully_charged is True
    assert console.series is None
    assert console.quest is None
    # The signal went out once, at 35
    assert len(signals(iot)) == 1


async def test_a_partial_series_step_continues_after_its_follow_up(db, iot, linked):
    player, device = linked
    await run(db, iot, device, await open_quest(db, player), measurement_of("afternoon"))
    step_1 = await open_quest(db, player)
    await run(db, iot, device, step_1, measurement(outdoor_seconds=300))
    assert await energy(db, player) == 35 + 13
    follow_up = await open_quest(db, player)
    assert (follow_up.params, follow_up.energy_reward) == ({"minutes": 5}, 12)
    assert (await build_console_read(db, player.id)).series.step == 1

    await run(db, iot, device, follow_up, measurement(outdoor_seconds=300))
    assert await energy(db, player) == 60
    step_2 = await open_quest(db, player)
    assert step_2.quest_type == "stand_still"


async def test_energy_stops_at_100(db, iot, linked):
    player, device = linked
    player.comm_energy = 90
    await db.commit()
    quest = await give_quest(db, player, QuestType.STAND_STILL, {"seconds": 30}, 15)
    _, result = await run(db, iot, device, quest, measurement(longest_still_s=30))
    assert result.energy_gained == 10
    assert await energy(db, player) == 100
    assert FULLY_CHARGED_TEMPLATE in await templates(db, player)
    assert await open_quest(db, player) is None


async def test_a_test_quest_does_not_start_the_series(db, iot, linked):
    player, device = linked
    player.comm_energy = 40
    await db.commit()
    place = await make_place(db, await make_play_area(db))
    quest = await give_quest(db, player, QuestType.GO_TO_PLACE, {"place_id": place.id, "radius_m": 10}, 10)
    quest.source = QuestSource.TEST
    await db.commit()
    await run(db, iot, device, quest, measurement(min_target_distance_m=3))
    assert await energy(db, player) == 50
    assert await open_quest(db, player) is None


# --- Recalculation, no quest, quest no longer open ----------------------------------------------------------


async def test_recalculation_changes_no_energy_or_quests(db, iot, linked):
    player, device = linked
    quest = await open_quest(db, player)
    outing, first = await run(db, iot, device, quest, measurement_of("partial"))
    assert first.energy_gained == 20
    quests_before = (await db.scalars(select(Quest.id, Quest.status).order_by(Quest.id))).all()
    published_before = len(iot.broker.published)

    # Recalculated with a better measurement: details and fraction change, energy and quests do not
    result = await evaluate_outing(db, iot, outing, measurement_of("afternoon"), first_time=False)
    assert result.id == first.id
    assert result.passed is True
    assert result.fraction == 1.0
    assert result.details[0]["measured"] == 3
    assert result.energy_gained == 20
    assert await energy(db, player) == 25
    assert (await db.scalars(select(Quest.id, Quest.status).order_by(Quest.id))).all() == quests_before
    assert len(iot.broker.published) == published_before
    await db.refresh(outing)
    assert outing.status == OutingStatus.EVALUATED


async def test_without_an_open_quest_passed_is_null_and_no_energy(db, iot, linked):
    player, device = linked
    _, result = await run(db, iot, device, None, measurement_of("afternoon"))
    assert result.passed is None
    assert result.fraction is None
    assert result.details == []
    assert result.energy_gained == 0
    assert result.outdoor_seconds == 720
    assert await energy(db, player) == 5
    assert (await open_quest(db, player)).status == QuestStatus.OPEN


async def test_a_quest_that_is_no_longer_open_gives_no_energy(db, iot, linked):
    player, device = linked
    quest = await open_quest(db, player)
    await run(db, iot, device, quest, measurement_of("afternoon"))
    # A second outing that started while the same quest was open
    _, result = await run(db, iot, device, quest, measurement_of("afternoon"))
    assert result.passed is True
    assert result.energy_gained == 0
    assert await energy(db, player) == 35


async def test_evaluating_twice_for_the_first_time_counts_once(db, iot, linked):
    player, device = linked
    quest = await open_quest(db, player)
    outing, _ = await run(db, iot, device, quest, measurement_of("afternoon"))
    result = await evaluate_outing(db, iot, outing, measurement_of("afternoon"), first_time=True)
    assert result.energy_gained == 30
    assert await energy(db, player) == 35
    open_quests = (
        await db.scalars(select(Quest).where(Quest.player_id == player.id, Quest.status == QuestStatus.OPEN))
    ).all()
    assert len(open_quests) == 1


async def test_without_weather_is_stored(db, iot, linked):
    _, device = linked
    _, result = await run(db, iot, device, None, measurement(weather_used=False))
    assert result.weather_used is False
