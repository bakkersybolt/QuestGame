"""Contract of PUT /api/v1/devices/{id}/login-code and POST /api/v1/devices/{id}/unlink (owner: track A).
Admin only: the success cases, the rows of the error code table (404, 409, 422) and the published mode."""

import pytest

from app.api.v1.endpoints.devices import CODE_IN_USE
from app.main import app
from tests.factories import make_device, make_linked_player

API = "/api/v1/devices/comm-1"

ENDPOINTS = [
    ("PUT", f"{API}/login-code", {"login_code": "3751"}),
    ("POST", f"{API}/unlink", None),
]
IDS = ["PUT login-code", "POST unlink"]


async def test_set_the_code(client, db):
    await make_device(db, "comm-1")
    response = await client.put(f"{API}/login-code", json={"login_code": "3751"})
    assert response.status_code == 200
    assert response.json()["login_code"] == "3751"
    assert (await client.get(API)).json()["login_code"] == "3751"


async def test_null_clears_the_code(client, db):
    await make_device(db, "comm-1", login_code="3751")
    response = await client.put(f"{API}/login-code", json={"login_code": None})
    assert response.status_code == 200
    assert response.json()["login_code"] is None


async def test_same_code_again_on_the_same_device_is_fine(client, db):
    await make_device(db, "comm-1", login_code="3751")
    assert (await client.put(f"{API}/login-code", json={"login_code": "3751"})).status_code == 200


async def test_code_of_another_device_is_409(client, db):
    await make_device(db, "comm-1")
    await make_device(db, "comm-2", login_code="3751")
    response = await client.put(f"{API}/login-code", json={"login_code": "3751"})
    assert response.status_code == 409
    assert response.json()["detail"] == CODE_IN_USE == "Deze code is al in gebruik"


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_unknown_device_is_404(client, method, path, body):
    assert (await client.request(method, path, json=body)).status_code == 404


async def test_unlink_a_linked_device(client, db, iot):
    player, _ = await make_linked_player(db)
    assert (await client.post(f"{API}/unlink")).status_code == 204
    device = (await client.get(API)).json()
    assert device["player_id"] is None
    assert device["mode"] == "unlinked"
    assert device["login_code"] == "3751"  # the code stays
    assert iot.broker.modes() == [("comm-1", "unlinked")]
    # The data of the player stay (a reset is POST /player/reset-onboarding)
    assert (await client.get("/api/v1/player")).json()["onboarded_at"] is not None


async def test_unlink_a_device_that_is_not_linked_is_204_without_publish(client, db, iot):
    await make_device(db, "comm-1")
    assert (await client.post(f"{API}/unlink")).status_code == 204
    assert iot.broker.modes() == []


async def test_get_device_shows_code_player_and_mode(client, db):
    player, _ = await make_linked_player(db)
    device = (await client.get(API)).json()
    assert (device["login_code"], device["player_id"], device["mode"]) == ("3751", player.id, "low_energy")


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_player_gets_403(player_client, method, path, body):
    response = await player_client.request(method, path, json=body)
    assert response.status_code == 403
    assert response.json()["detail"] == "Dit mag alleen de beheerder"


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_endpoint_needs_the_cookie(anon_client, method, path, body):
    assert (await anon_client.request(method, path, json=body)).status_code == 401


@pytest.mark.parametrize("code", ["375", "37510", "37a1", "", 3751])
async def test_login_code_must_be_four_digits(client, code):
    assert (await client.put(f"{API}/login-code", json={"login_code": code})).status_code == 422


def test_openapi_documents_the_error_codes():
    paths = app.openapi()["paths"]
    put = paths["/api/v1/devices/{device_id}/login-code"]["put"]["responses"]
    assert {"200", "404", "409", "422"} <= set(put)
    unlink = paths["/api/v1/devices/{device_id}/unlink"]["post"]["responses"]
    assert {"204", "404"} <= set(unlink)
    assert "501" not in put and "501" not in unlink
