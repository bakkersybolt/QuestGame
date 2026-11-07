"""The compass resolution (app/services/compass.py): what a device points to, for the app and the topic.

Owner after the foundation: track A (publication moments, endpoints).
"""

from app.iot import contract
from app.models.device import CompassMode
from app.models.quest import QuestSource, QuestStatus
from app.services.compass import build_compass_state, device_read, resolve_compass_message
from tests.factories import (
    SHED_LAT_E6,
    SHED_LON_E6,
    make_device,
    make_go_to_place_quest,
    make_linked_player_with_place,
)

OFF = {"v": 1, "mode": "off"}


async def test_a_new_device_points_to_the_quest_but_has_none(db):
    device = await make_device(db)
    assert device.compass_mode == CompassMode.QUEST
    state = await build_compass_state(db, device)
    assert (state.mode, state.target) == (CompassMode.QUEST, None)
    assert await resolve_compass_message(db, device) == OFF


async def test_off_and_north(db):
    device = await make_device(db, compass_mode=CompassMode.OFF)
    assert await resolve_compass_message(db, device) == OFF
    device.compass_mode = CompassMode.NORTH
    assert await resolve_compass_message(db, device) == {"v": 1, "mode": "north"}
    assert (await build_compass_state(db, device)).target is None


async def test_onboarding_quest_has_no_place_so_off(db):
    _, device, _ = await make_linked_player_with_place(db)
    assert await resolve_compass_message(db, device) == OFF
    assert (await build_compass_state(db, device)).target is None


async def test_go_to_place_points_to_the_place(db):
    player, device, place = await make_linked_player_with_place(db)
    quest = await make_go_to_place_quest(db, player, place, radius_m=15)
    message = await resolve_compass_message(db, device)
    assert message == {"v": 1, "mode": "target", "lat_e6": SHED_LAT_E6, "lon_e6": SHED_LON_E6, "radius_m": 15}
    contract.Compass.model_validate(message)
    state = await build_compass_state(db, device)
    assert state.target is not None
    assert state.target.model_dump() == {
        "quest_id": quest.id,
        "place_id": place.id,
        "place_name": "Schuur",
        "radius_m": 15,
    }


async def test_north_ignores_the_quest(db):
    player, device, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    device.compass_mode = CompassMode.NORTH
    assert await resolve_compass_message(db, device) == {"v": 1, "mode": "north"}
    assert (await build_compass_state(db, device)).target is None


async def test_dismissed_place_is_off(db):
    player, device, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    place.dismissed = True
    await db.commit()
    assert await resolve_compass_message(db, device) == OFF
    assert (await build_compass_state(db, device)).target is None


async def test_closed_quest_is_off(db):
    player, device, place = await make_linked_player_with_place(db)
    quest = await make_go_to_place_quest(db, player, place)
    quest.status = QuestStatus.CANCELLED
    await db.commit()
    assert await resolve_compass_message(db, device) == OFF


async def test_unlinked_device_is_off(db):
    player, device, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place, source=QuestSource.CHAPTER)
    device.player_id = None
    await db.commit()
    assert await resolve_compass_message(db, device) == OFF


async def test_device_read_has_the_compass(db):
    player, device, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    read = await device_read(db, device)
    assert read.device_id == "comm-1"
    assert read.compass.target is not None
    assert read.compass.target.place_name == "Schuur"
