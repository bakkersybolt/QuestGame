"""Contract of PUT /api/v1/devices/{id}/login-code and POST /api/v1/devices/{id}/unlink (owner: track A).
Admin only. The foundation expects 501; track A replaces those tests with the success cases (200, 204) and
the rows of the error code table (404, 409)."""

import pytest

from app.main import app
from tests.factories import make_device

API = "/api/v1/devices/comm-1"

ENDPOINTS = [
    ("PUT", f"{API}/login-code", {"login_code": "3751"}),
    ("POST", f"{API}/unlink", None),
]
IDS = ["PUT login-code", "POST unlink"]


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_stub_answers_501_for_the_admin(client, db, method, path, body):
    await make_device(db, "comm-1")
    assert (await client.request(method, path, json=body)).status_code == 501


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
    assert {"204", "404"} <= set(paths["/api/v1/devices/{device_id}/unlink"]["post"]["responses"])
