"""Contract of GET /api/v1/player-map (owner: track B) and GET /api/v1/play-area/map.svg for the player: the
success case and the 409 without a polygon."""

from app.main import app
from tests.factories import make_place, make_play_area

API = "/api/v1/player-map"


async def test_player_gets_the_map(player_client, db):
    await make_place(db, await make_play_area(db))
    response = await player_client.get(API)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"base_label", "places", "overzij_color"}
    assert set(body["places"][0]) == {"number", "name", "kind", "distance_m", "direction"}


async def test_admin_gets_the_map(client, db):
    await make_play_area(db)
    response = await client.get(API)
    assert response.status_code == 200
    assert response.json()["places"] == []


async def test_without_polygon_is_409(player_client, db):
    await make_play_area(db, boundary=None)
    response = await player_client.get(API)
    assert response.status_code == 409
    assert response.json()["detail"] == "De kaart is nog niet klaar"


async def test_endpoint_needs_the_cookie(anon_client):
    response = await anon_client.get(API)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


async def test_player_may_fetch_the_map_svg(player_client, db):
    await make_play_area(db, boundary=None)
    response = await player_client.get("/api/v1/play-area/map.svg")
    assert response.status_code == 409
    assert response.json()["detail"] == "Teken eerst je speelveld"


async def test_map_svg_for_the_player_has_no_address(player_client, client, db):
    play_area = await make_play_area(db)
    play_area.address = "Teststraat 1, Testdorp"
    await db.commit()

    player_svg = (await player_client.get("/api/v1/play-area/map.svg")).text
    assert 'aria-label="Kaart van je erf"' in player_svg
    assert "Teststraat" not in player_svg

    admin_svg = (await client.get("/api/v1/play-area/map.svg")).text
    assert 'aria-label="Game-map rond Teststraat 1, Testdorp"' in admin_svg


def test_openapi_documents_the_error_codes():
    responses = app.openapi()["paths"][API]["get"]["responses"]
    assert {"200", "409"} <= set(responses)
    assert "501" not in responses
