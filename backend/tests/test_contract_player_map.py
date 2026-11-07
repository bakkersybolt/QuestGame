"""Contract of GET /api/v1/player-map (owner: track B) and GET /api/v1/play-area/map.svg for the player. The
foundation expects 501; track B replaces that test with the success case and the 409 without a polygon."""

from app.main import app
from tests.factories import make_play_area

API = "/api/v1/player-map"


async def test_stub_answers_501_for_the_player(player_client):
    assert (await player_client.get(API)).status_code == 501


async def test_stub_answers_501_for_the_admin(client):
    assert (await client.get(API)).status_code == 501


async def test_endpoint_needs_the_cookie(anon_client):
    response = await anon_client.get(API)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


async def test_player_may_fetch_the_map_svg(player_client, db):
    await make_play_area(db, boundary=None)
    response = await player_client.get("/api/v1/play-area/map.svg")
    assert response.status_code == 409
    assert response.json()["detail"] == "Teken eerst je speelveld"


def test_openapi_documents_the_error_codes():
    assert {"200", "409"} <= set(app.openapi()["paths"][API]["get"]["responses"])
