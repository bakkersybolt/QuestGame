"""Contract of PUT /devices/{id}/compass and POST/DELETE /player/test-quest (owner: track A).

One test per row of the error code table in the sprint 5b build plan; the behaviour behind a 2xx is in
test_compass.py (publishing) and test_test_quest.py (the quests).
"""

import pytest

from tests.factories import make_device, make_linked_player_with_place

COMPASS = "/api/v1/devices/comm-1/compass"
TEST_QUEST = "/api/v1/player/test-quest"


async def test_device_has_its_compass(client, db):
    await make_device(db)
    device = (await client.get("/api/v1/devices/comm-1")).json()
    assert device["compass"] == {"mode": "quest", "target": None}
    listed = (await client.get("/api/v1/devices")).json()
    assert listed[0]["compass"] == {"mode": "quest", "target": None}


# --- PUT /devices/{id}/compass ---


async def test_compass_of_an_unknown_device_is_404(client):
    response = await client.put("/api/v1/devices/nope/compass", json={"mode": "north"})
    assert response.status_code == 404
    assert "detail" in response.json()


@pytest.mark.parametrize("body", [{"mode": "target"}, {"mode": ""}, {}, {"mode": "north", "extra": 1}])
async def test_compass_with_a_wrong_mode_is_422(client, db, body):
    await make_device(db)
    assert (await client.put(COMPASS, json=body)).status_code == 422


async def test_compass_by_the_player_is_403(player_client, db, iot):
    await make_device(db)
    assert (await player_client.put(COMPASS, json={"mode": "north"})).status_code == 403
    assert iot.broker.published == []


async def test_compass_gives_the_device(client, db):
    await make_device(db)
    response = await client.put(COMPASS, json={"mode": "north"})
    assert response.status_code == 200
    body = response.json()
    assert (body["device_id"], body["compass"]) == ("comm-1", {"mode": "north", "target": None})


# --- POST /player/test-quest ---


async def test_test_quest_to_an_unknown_place_is_404(client, db):
    await make_linked_player_with_place(db)
    response = await client.post(TEST_QUEST, json={"place_id": 999, "radius_m": 10})
    assert response.status_code == 404


async def test_test_quest_to_a_dismissed_place_is_404(client, db):
    _, _, place = await make_linked_player_with_place(db)
    place.dismissed = True
    await db.commit()
    response = await client.post(TEST_QUEST, json={"place_id": place.id})
    assert response.status_code == 404


@pytest.mark.parametrize("radius_m", [4, 31, -1])
async def test_test_quest_radius_out_of_range_is_422(client, db, radius_m):
    _, _, place = await make_linked_player_with_place(db)
    response = await client.post(TEST_QUEST, json={"place_id": place.id, "radius_m": radius_m})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "radius_m"


async def test_test_quest_without_a_linked_device_is_409(client, db):
    _, device, place = await make_linked_player_with_place(db)
    device.player_id = None
    await db.commit()
    response = await client.post(TEST_QUEST, json={"place_id": place.id})
    assert response.status_code == 409
    assert response.json()["detail"] == "Er is geen communicator gekoppeld."


async def test_test_quest_by_the_player_is_403(player_client):
    response = await player_client.post(TEST_QUEST, json={"place_id": 1, "radius_m": 10})
    assert response.status_code == 403


async def test_test_quest_is_201_with_the_quest(client, db):
    _, _, place = await make_linked_player_with_place(db)
    response = await client.post(TEST_QUEST, json={"place_id": place.id})
    assert response.status_code == 201
    body = response.json()
    assert body["place_id"] == place.id
    assert body["place_name"] == "Schuur"
    assert body["radius_m"] == 10
    assert body["instruction"] == "Ga naar Schuur. Volg het licht van je communicator."
    assert isinstance(body["id"], int)


# --- DELETE /player/test-quest ---


async def test_stop_without_a_test_quest_is_204(client, db):
    await make_linked_player_with_place(db)
    assert (await client.delete(TEST_QUEST)).status_code == 204


async def test_stop_by_the_player_is_403(player_client):
    assert (await player_client.delete(TEST_QUEST)).status_code == 403


async def test_stop_is_204(client, db):
    _, _, place = await make_linked_player_with_place(db)
    assert (await client.post(TEST_QUEST, json={"place_id": place.id})).status_code == 201
    assert (await client.delete(TEST_QUEST)).status_code == 204


# --- command align_ring (through POST /devices/{id}/commands) ---


@pytest.mark.parametrize("step", ["start", "confirm", "cancel"])
async def test_align_ring_command_is_sent(client, db, iot, step):
    await make_device(db)
    response = await client.post(
        "/api/v1/devices/comm-1/commands", json={"name": "align_ring", "args": {"step": step}}
    )
    assert response.status_code == 202, response.text
    assert response.json()["args"] == {"step": step}
    assert iot.broker.commands[-1][1].name == "align_ring"
    assert iot.broker.commands[-1][1].args == {"step": step}


@pytest.mark.parametrize("args", [{}, {"step": "stop"}, {"step": 1}])
async def test_align_ring_with_a_wrong_step_is_422(client, db, iot, args):
    await make_device(db)
    response = await client.post("/api/v1/devices/comm-1/commands", json={"name": "align_ring", "args": args})
    assert response.status_code == 422


async def test_align_ring_by_the_player_is_403(player_client, db, iot):
    await make_device(db)
    body = {"name": "align_ring", "args": {"step": "start"}}
    assert (await player_client.post("/api/v1/devices/comm-1/commands", json=body)).status_code == 403


async def test_contract_lists_align_ring(client):
    schema = (await client.get("/api/v1/contract")).json()["commands"]["align_ring"]
    assert schema["properties"]["step"]["enum"] == ["start", "confirm", "cancel"]
