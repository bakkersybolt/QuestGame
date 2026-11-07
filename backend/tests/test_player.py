"""GET and PUT /api/v1/player: the one player, for the player and the admin."""

from datetime import datetime

from tests.factories import LINKED_AT, make_linked_player

API = "/api/v1/player"


async def test_new_player(player_client):
    assert (await player_client.get(API)).json() == {
        "id": player_client.player_id,
        "name": "Speler",
        "age": None,
        "comm_energy": 5,
        "buddy_element": None,
        "onboarded_at": None,
    }


async def test_onboarded_player(client, db):
    player, _ = await make_linked_player(db)
    body = (await client.get(API)).json()
    assert body["id"] == player.id
    assert body["buddy_element"] == "wind"
    assert datetime.fromisoformat(body["onboarded_at"]) == LINKED_AT


async def test_put_replaces_name_and_age(player_client):
    response = await player_client.put(API, json={"name": "  Sam  ", "age": 9})
    assert response.status_code == 200
    assert (response.json()["name"], response.json()["age"]) == ("Sam", 9)
    response = await player_client.put(API, json={"name": "Sam"})
    assert response.json()["age"] is None
    assert (await player_client.get(API)).json()["name"] == "Sam"


async def test_put_keeps_energy_and_onboarding(client, db):
    await make_linked_player(db)
    body = (await client.put(API, json={"name": "Noor", "age": 11})).json()
    assert (body["comm_energy"], body["buddy_element"]) == (5, "wind")
    assert body["onboarded_at"] is not None


async def test_admin_and_player_see_the_same_player(client, player_client):
    assert (await client.get(API)).json() == (await player_client.get(API)).json()
