"""The test quest of #9 (POST/DELETE /player/test-quest, sprint 5b): quests, compass and the player view.

Error codes are in test_contract_compass.py.
"""

from typing import Any

from sqlalchemy import select

from app.iot import contract
from app.models.play_area import PlayArea
from app.models.quest import Quest, QuestSource, QuestStatus
from app.services.quest_catalog import QuestType
from tests.factories import (
    SHED_LAT_E6,
    SHED_LON_E6,
    make_device,
    make_linked_player_with_place,
    make_place,
)

TEST_QUEST = "/api/v1/player/test-quest"
LOGIN = "/api/v1/auth/player-login"
RESET = "/api/v1/player/reset-onboarding"
OFF = {"v": 1, "mode": "off"}


def compasses(broker: Any) -> list[tuple[str, dict[str, Any]]]:
    """The published compass messages as (device_id, payload); all retained with QoS 1."""
    result = []
    for topic, payload, qos, retain in broker.published:
        parsed = contract.parse_topic(topic)
        if parsed and parsed[1] == contract.KIND_COMPASS:
            assert (qos, retain) == (contract.COMPASS_QOS, contract.COMPASS_RETAIN), topic
            contract.Compass.model_validate(payload)
            result.append((parsed[0], payload))
    return result


def target(radius_m: int = 10) -> dict[str, Any]:
    return {"v": 1, "mode": "target", "lat_e6": SHED_LAT_E6, "lon_e6": SHED_LON_E6, "radius_m": radius_m}


async def _quests(db, player_id: int) -> list[tuple[str, str, str]]:
    rows = await db.scalars(
        select(Quest)
        .where(Quest.player_id == player_id)
        .order_by(Quest.id)
        .execution_options(populate_existing=True)
    )
    return [(q.source, q.quest_type, q.status) for q in rows]


async def test_give_cancels_the_open_quest_and_points_the_compass(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    response = await client.post(TEST_QUEST, json={"place_id": place.id, "radius_m": 15})
    assert response.status_code == 201
    assert await _quests(db, player.id) == [
        (QuestSource.ONBOARDING, "run_intervals", QuestStatus.CANCELLED),
        (QuestSource.TEST, QuestType.GO_TO_PLACE, QuestStatus.OPEN),
    ]
    quest = await db.get(Quest, response.json()["id"])
    assert quest is not None
    assert (quest.place_id, quest.params, quest.energy_reward) == (
        place.id,
        {"place_id": place.id, "radius_m": 15},
        10,
    )
    assert compasses(iot.broker) == [("comm-1", target(15))]


async def test_a_second_test_quest_replaces_the_first(client, db, iot):
    player, device, place = await make_linked_player_with_place(db)
    play_area = await db.get(PlayArea, place.play_area_id)
    pond = await make_place(db, play_area, name="Vijver", kind="pond", lat=52.0901, lon=5.1205)
    await client.post(TEST_QUEST, json={"place_id": place.id})
    response = await client.post(TEST_QUEST, json={"place_id": pond.id, "radius_m": 20})
    assert response.json()["place_name"] == "Vijver"
    statuses = [status for _, _, status in await _quests(db, player.id)]
    assert statuses == [QuestStatus.CANCELLED, QuestStatus.CANCELLED, QuestStatus.OPEN]
    last = compasses(iot.broker)[-1][1]
    assert (last["mode"], last["radius_m"], last["lat_e6"]) == ("target", 20, 52_090_100)
    read = (await client.get(f"/api/v1/devices/{device.device_id}")).json()
    assert read["compass"]["target"]["place_name"] == "Vijver"


async def test_give_publishes_to_every_linked_device(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    await make_device(db, "comm-2", player_id=player.id)
    await client.post(TEST_QUEST, json={"place_id": place.id})
    assert [device_id for device_id, _ in compasses(iot.broker)] == ["comm-1", "comm-2"]


async def test_give_without_broker_still_gives_the_quest(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    iot.broker.connected = False
    assert (await client.post(TEST_QUEST, json={"place_id": place.id})).status_code == 201
    assert (QuestSource.TEST, QuestType.GO_TO_PLACE, QuestStatus.OPEN) in await _quests(db, player.id)


async def test_a_disabled_place_is_allowed(client, db):
    _, _, place = await make_linked_player_with_place(db)
    place.enabled = False
    await db.commit()
    assert (await client.post(TEST_QUEST, json={"place_id": place.id})).status_code == 201


async def test_stop_cancels_the_test_quest_and_turns_the_compass_off(client, db, iot):
    player, _, place = await make_linked_player_with_place(db)
    await client.post(TEST_QUEST, json={"place_id": place.id})
    assert (await client.delete(TEST_QUEST)).status_code == 204
    assert [status for _, _, status in await _quests(db, player.id)] == [QuestStatus.CANCELLED] * 2
    assert compasses(iot.broker) == [("comm-1", target()), ("comm-1", OFF)]


async def test_stop_leaves_another_open_quest_alone(client, db, iot):
    player, _, _ = await make_linked_player_with_place(db)
    assert (await client.delete(TEST_QUEST)).status_code == 204
    assert await _quests(db, player.id) == [(QuestSource.ONBOARDING, "run_intervals", QuestStatus.OPEN)]
    assert compasses(iot.broker) == []


async def test_stop_twice_is_harmless(client, db, iot):
    _, _, place = await make_linked_player_with_place(db)
    await client.post(TEST_QUEST, json={"place_id": place.id})
    await client.delete(TEST_QUEST)
    assert (await client.delete(TEST_QUEST)).status_code == 204
    assert len(compasses(iot.broker)) == 2


async def test_the_console_is_notified(client, db, monkeypatch):
    notified: list[int] = []

    async def record(player_id: int) -> None:
        notified.append(player_id)

    monkeypatch.setattr("app.api.v1.endpoints.player.notify_console", record)
    player, _, place = await make_linked_player_with_place(db)
    await client.post(TEST_QUEST, json={"place_id": place.id})
    await client.delete(TEST_QUEST)
    await client.delete(TEST_QUEST)  # nothing to do: no signal
    assert notified == [player.id, player.id]


async def test_the_player_view_shows_the_go_to_place_quest(client, db):
    """#2 (the console) shows the open quest; a go_to_place quest must not break it."""
    _, _, place = await make_linked_player_with_place(db)
    await client.post(TEST_QUEST, json={"place_id": place.id})
    response = await client.get("/api/v1/console")
    assert response.status_code == 200, response.text
    quest = response.json()["quest"]
    assert (quest["source"], quest["quest_type"], quest["status"]) == ("test", "go_to_place", "open")
    assert quest["instruction"] == "Ga naar Schuur. Volg het licht van je communicator."


async def test_reset_brings_the_onboarding_quest_back_after_a_test_quest(client, anon_client, db, iot):
    """The onboarding quest was cancelled by the test quest; reset and a new login create it again."""
    player, _, place = await make_linked_player_with_place(db)
    await client.post(TEST_QUEST, json={"place_id": place.id})
    assert (await client.post(RESET)).status_code == 204
    assert compasses(iot.broker)[-1] == ("comm-1", OFF)
    assert await _quests(db, player.id) == []
    login = await anon_client.post(LOGIN, json={"device_id": "comm-1", "code": "3751"})
    assert login.status_code == 204
    assert await _quests(db, player.id) == [(QuestSource.ONBOARDING, "run_intervals", QuestStatus.OPEN)]


async def test_linking_again_points_the_compass_at_the_open_test_quest(client, anon_client, db, iot):
    """Unlinking keeps the quest; the next player login links again and publishes the compass (auth.py)."""
    _, _, place = await make_linked_player_with_place(db)
    await client.post(TEST_QUEST, json={"place_id": place.id})
    assert (await client.post("/api/v1/devices/comm-1/unlink")).status_code == 204
    assert compasses(iot.broker)[-1] == ("comm-1", OFF)
    login = await anon_client.post(LOGIN, json={"device_id": "comm-1", "code": "3751"})
    assert login.status_code == 204
    assert compasses(iot.broker)[-1] == ("comm-1", target())
