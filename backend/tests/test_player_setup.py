"""Startup creates the one player; the quest catalog checks quest parameters (sprint 5)."""

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from app.models.player import Player
from app.services.player_setup import ensure_player
from app.services.quest_catalog import (
    ONBOARDING_QUEST_PARAMS,
    ONBOARDING_QUEST_TYPE,
    QUEST_CATALOG,
    QuestType,
    UnknownQuestType,
    go_to_place_instruction,
    validate_params,
)
from tests.factories import make_linked_player


async def test_ensure_player_creates_one_player_once(db):
    first = await ensure_player(db)
    second = await ensure_player(db)
    assert first.id == second.id
    assert (first.name, first.comm_energy, first.onboarded_at, first.buddy_element) == (
        "Speler",
        5,
        None,
        None,
    )
    assert await db.scalar(select(func.count()).select_from(Player)) == 1


async def test_linked_player_has_the_start_state(db):
    player, device = await make_linked_player(db)
    await db.refresh(player, ["guardians", "meters", "quests", "messages"])
    assert len(player.guardians) == 4 and len(player.meters) == 9
    working = {m.key for m in player.meters if m.state == "working"}
    assert working == {"battery", "movement", "connection"}
    assert [q.status for q in player.quests] == ["open"]
    assert device.player_id == player.id and device.mode == "low_energy"


async def test_deleting_a_player_unlinks_the_device(db):
    player, device = await make_linked_player(db)
    await db.delete(player)
    await db.commit()
    await db.refresh(device)
    assert device.player_id is None


def test_catalog_has_the_poc_types():
    assert set(QUEST_CATALOG) == {
        QuestType.RUN_INTERVALS,
        QuestType.STAND_STILL,
        QuestType.BE_OUTSIDE,
        QuestType.GO_TO_PLACE,
    }
    assert validate_params(ONBOARDING_QUEST_TYPE, ONBOARDING_QUEST_PARAMS) == {"runs": 3, "seconds": 20}
    assert validate_params("stand_still", {"seconds": 30}) == {"seconds": 30}
    assert validate_params("be_outside", {"minutes": 5}) == {"minutes": 5}
    assert validate_params("go_to_place", {"place_id": 7}) == {"place_id": 7, "radius_m": 10}
    assert validate_params("go_to_place", {"place_id": 7, "radius_m": 30}) == {"place_id": 7, "radius_m": 30}


def test_go_to_place_instruction():
    assert go_to_place_instruction("Schuur") == "Ga naar Schuur. Volg het licht van je communicator."


@pytest.mark.parametrize(
    ("quest_type", "params"),
    [
        ("run_intervals", {"runs": 0, "seconds": 20}),
        ("run_intervals", {"runs": 6, "seconds": 20}),
        ("run_intervals", {"runs": 3, "seconds": 9}),
        ("run_intervals", {"runs": 3, "seconds": 61}),
        ("run_intervals", {"runs": 3, "seconds": 20, "extra": 1}),
        ("stand_still", {"seconds": 121}),
        ("be_outside", {"minutes": 4}),
        ("be_outside", {"minutes": 61}),
        ("go_to_place", {}),
        ("go_to_place", {"place_id": 7, "radius_m": 4}),
        ("go_to_place", {"place_id": 7, "radius_m": 31}),
    ],
)
def test_catalog_refuses_params_outside_the_limits(quest_type, params):
    with pytest.raises(ValidationError):
        validate_params(quest_type, params)


def test_catalog_refuses_an_unknown_type():
    with pytest.raises(UnknownQuestType):
        validate_params("fly", {})
