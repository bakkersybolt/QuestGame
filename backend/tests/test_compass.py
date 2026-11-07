"""The compass resolution (app/services/compass.py): what a device points to, for the app and the topic.

Owner after the foundation: track A (publication moments, endpoints).
"""

import pytest

from app.iot import contract
from app.iot.service import publish_all_compass, publish_compass
from app.models.device import CompassMode
from app.models.quest import QuestSource, QuestStatus
from app.services.compass import (
    build_compass_state,
    device_read,
    devices_pointing_to_place,
    resolve_compass_message,
)
from tests.factories import (
    SHED_LAT_E6,
    SHED_LON_E6,
    make_device,
    make_go_to_place_quest,
    make_linked_player_with_place,
)
from tests.test_test_quest import compasses, target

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


async def test_quest_without_a_place_is_off(db):
    """A go_to_place quest whose place link is gone (e.g. deleted: SET NULL) points nowhere."""
    player, device, place = await make_linked_player_with_place(db)
    quest = await make_go_to_place_quest(db, player, place)
    quest.place_id = None
    await db.commit()
    assert await resolve_compass_message(db, device) == OFF


# --- Publishing (retained, QoS 1) ---


async def test_publish_compass_is_retained_qos1(db, iot):
    player, device, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    assert await publish_compass(iot.broker, db, device) is True
    assert iot.broker.published == [("devices/comm-1/compass", target(), 1, True)]


async def test_publish_compass_without_broker_returns_false(db, iot):
    device = await make_device(db)
    iot.broker.connected = False
    assert await publish_compass(iot.broker, db, device) is False


async def test_every_compass_again_after_connect(db, iot):
    player, _, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    await make_device(db, "comm-2", compass_mode=CompassMode.NORTH)
    await make_device(db, "comm-3")
    assert await publish_all_compass(db, iot.broker) == 3
    assert compasses(iot.broker) == [
        ("comm-1", target()),
        ("comm-2", {"v": 1, "mode": "north"}),
        ("comm-3", OFF),
    ]


async def test_every_compass_without_broker_stops_quietly(db, iot):
    await make_device(db)
    iot.broker.connected = False
    assert await publish_all_compass(db, iot.broker) == 0


async def test_devices_pointing_to_place(db):
    player, device, place = await make_linked_player_with_place(db)
    assert await devices_pointing_to_place(db, place.id) == []
    await make_go_to_place_quest(db, player, place)
    assert [d.device_id for d in await devices_pointing_to_place(db, place.id)] == ["comm-1"]
    device.compass_mode = CompassMode.NORTH
    await db.commit()
    assert await devices_pointing_to_place(db, place.id) == []


@pytest.mark.parametrize(
    ("mode", "expected"),
    [("north", {"v": 1, "mode": "north"}), ("off", OFF), ("quest", target())],
)
async def test_put_compass_saves_and_publishes(client, db, iot, mode, expected):
    player, device, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    response = await client.put("/api/v1/devices/comm-1/compass", json={"mode": mode})
    assert response.status_code == 200
    assert response.json()["compass"]["mode"] == mode
    await db.refresh(device)
    assert device.compass_mode == mode
    assert compasses(iot.broker) == [("comm-1", expected)]


async def test_put_compass_without_broker_still_saves(client, db, iot):
    device = await make_device(db)
    iot.broker.connected = False
    assert (await client.put("/api/v1/devices/comm-1/compass", json={"mode": "off"})).status_code == 200
    await db.refresh(device)
    assert device.compass_mode == CompassMode.OFF


async def test_a_new_device_publishes_its_compass(client, iot):
    """Overwrites a retained compass of an earlier device with the same id."""
    response = await client.post("/api/v1/devices", json={"name": "Comm", "device_id": "comm-9"})
    assert response.status_code == 201
    assert compasses(iot.broker) == [("comm-9", OFF)]


async def test_moving_the_place_publishes_the_new_target(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    response = await client.patch(
        f"/api/v1/play-area/places/{place.id}", json={"lat": 52.0902, "lon": 5.1212}
    )
    assert response.status_code == 200, response.text
    assert compasses(iot.broker) == [
        ("comm-1", {"v": 1, "mode": "target", "lat_e6": 52_090_200, "lon_e6": 5_121_200, "radius_m": 10})
    ]


async def test_renaming_the_place_publishes_nothing(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    response = await client.patch(f"/api/v1/play-area/places/{place.id}", json={"name": "Hok"})
    assert response.status_code == 200
    assert compasses(iot.broker) == []


async def test_moving_another_place_publishes_nothing(client, db, iot):
    _, _, place = await make_linked_player_with_place(db)
    await client.patch(f"/api/v1/play-area/places/{place.id}", json={"lat": 52.0902, "lon": 5.1212})
    assert compasses(iot.broker) == []


async def test_deleting_the_place_turns_the_compass_off(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    assert (await client.delete(f"/api/v1/play-area/places/{place.id}")).status_code == 204
    assert compasses(iot.broker) == [("comm-1", OFF)]


async def test_dismissing_an_osm_place_turns_the_compass_off(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    place.source, place.osm_id = "osm", "node/1"
    await db.commit()
    await make_go_to_place_quest(db, player, place)
    assert (await client.delete(f"/api/v1/play-area/places/{place.id}")).status_code == 204
    assert compasses(iot.broker) == [("comm-1", OFF)]


async def test_unlink_turns_the_compass_off(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    assert (await client.post("/api/v1/devices/comm-1/unlink")).status_code == 204
    assert compasses(iot.broker) == [("comm-1", OFF)]


async def test_unlink_of_an_unlinked_device_publishes_no_compass(client, db, iot):
    await make_device(db)
    await client.post("/api/v1/devices/comm-1/unlink")
    assert compasses(iot.broker) == []


async def test_reset_turns_the_compass_off(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    await make_go_to_place_quest(db, player, place)
    assert (await client.post("/api/v1/player/reset-onboarding")).status_code == 204
    assert compasses(iot.broker) == [("comm-1", OFF)]


async def test_reset_keeps_north(client, db, iot):
    _, device, _ = await make_linked_player_with_place(db)
    device.compass_mode = CompassMode.NORTH
    await db.commit()
    await client.post("/api/v1/player/reset-onboarding")
    assert compasses(iot.broker) == [("comm-1", {"v": 1, "mode": "north"})]
