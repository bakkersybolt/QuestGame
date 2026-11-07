"""The map for the player (#11, GET /player-map): numbered places without address or coordinates."""

import json

from app.models.player import Player
from tests.factories import MEENSCHARWEG_ADDRESS, make_meenscharweg, make_place, make_play_area

API = "/api/v1/player-map"


async def test_places_with_distance_and_direction_but_no_coordinates(player_client, db):
    await make_meenscharweg(db)
    response = await player_client.get(API)
    assert response.status_code == 200
    body = response.json()

    assert body["base_label"] == "Jouw basis"
    assert body["places"], "the yard of erf.geojson has own targets"
    assert [p["number"] for p in body["places"]] == list(range(1, len(body["places"]) + 1))
    distances = [p["distance_m"] for p in body["places"]]
    assert distances == sorted(distances)
    for place in body["places"]:
        assert set(place) == {"number", "name", "kind", "distance_m", "direction"}
        assert place["distance_m"] == round(place["distance_m"], 1)
    raw = json.dumps(body)
    for secret in ("lat", "lon", "address", "Meenscharweg", MEENSCHARWEG_ADDRESS):
        assert secret not in raw


async def test_same_numbers_as_the_play_area(client, db):
    await make_meenscharweg(db)
    admin_places = (await client.get("/api/v1/play-area")).json()["places"]
    numbered = {p["number"]: p["name"] for p in admin_places if p["number"] is not None}
    player_places = (await client.get(API)).json()["places"]
    assert {p["number"]: p["name"] for p in player_places} == numbered


async def test_disabled_places_are_left_out(player_client, db):
    play_area = await make_play_area(db)
    await make_place(db, play_area, name="Aan")
    await make_place(db, play_area, name="Uit", enabled=False)
    await make_place(db, play_area, name="Weggedaan", source="osm", osm_id="node/1", dismissed=True)

    places = (await player_client.get(API)).json()["places"]
    assert [p["name"] for p in places] == ["Aan"]
    assert places[0]["kind"] == "custom"


async def test_overzij_color_is_the_comm_energy(player_client, db):
    await make_play_area(db)
    player = await db.get(Player, player_client.player_id)
    player.comm_energy = 42
    await db.commit()
    assert (await player_client.get(API)).json()["overzij_color"] == 42


async def test_new_player_has_the_start_colour(player_client, db):
    await make_play_area(db)
    assert (await player_client.get(API)).json()["overzij_color"] == 5


async def test_without_polygon_is_409_for_player_and_admin(player_client, client, db):
    await make_play_area(db, boundary=None)
    for http in (player_client, client):
        response = await http.get(API)
        assert response.status_code == 409
        assert response.json()["detail"] == "De kaart is nog niet klaar"


async def test_without_any_play_area_is_409(player_client):
    assert (await player_client.get(API)).status_code == 409
