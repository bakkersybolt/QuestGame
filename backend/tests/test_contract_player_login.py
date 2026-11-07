"""Contract of POST /api/v1/auth/player-login (owner: track A): status codes per row of the error code table,
validation and the OpenAPI contract. What linking does is in test_onboarding.py."""

import pytest

from app.api.v1.endpoints.auth import TOO_MANY_CODES, UNKNOWN_COMMUNICATOR
from app.core.security import LOGIN_MAX_FAILURES, SESSION_COOKIE, Role, read_session
from app.main import app
from tests.conftest import TEST_PASSWORD
from tests.factories import make_device

API = "/api/v1/auth/player-login"


async def test_right_code_gives_a_player_cookie(anon_client, db):
    await make_device(db, "comm-1", login_code="3751")
    response = await anon_client.post(API, json={"device_id": "comm-1", "code": "3751"})
    assert response.status_code == 204
    assert response.content == b""
    session = read_session(response.cookies[SESSION_COOKIE], TEST_PASSWORD)
    assert session is not None and session.role is Role.PLAYER and session.player_id > 0
    me = (await anon_client.get("/api/v1/auth/me")).json()
    assert me["role"] == "player"


async def test_unknown_communicator_is_404(anon_client):
    response = await anon_client.post(API, json={"device_id": "comm-1", "code": "3751"})
    assert response.status_code == 404
    assert response.json()["detail"] == UNKNOWN_COMMUNICATOR


@pytest.mark.parametrize("login_code", ["1234", None], ids=["wrong-code", "no-code-yet"])
async def test_wrong_code_or_no_code_is_401(anon_client, db, login_code):
    await make_device(db, "comm-1", login_code=login_code)
    response = await anon_client.post(API, json={"device_id": "comm-1", "code": "3751"})
    assert response.status_code == 401
    assert SESSION_COOKIE not in response.cookies


async def test_too_many_wrong_codes_is_429_also_for_the_right_one(anon_client, db):
    await make_device(db, "comm-1", login_code="3751")
    for _ in range(LOGIN_MAX_FAILURES):
        assert (await anon_client.post(API, json={"device_id": "comm-1", "code": "0000"})).status_code == 401
    response = await anon_client.post(API, json={"device_id": "comm-1", "code": "3751"})
    assert response.status_code == 429
    assert response.json()["detail"] == TOO_MANY_CODES


async def test_the_brake_is_per_communicator(anon_client, db):
    await make_device(db, "comm-1", login_code="3751")
    await make_device(db, "comm-2", login_code="4862")
    for _ in range(LOGIN_MAX_FAILURES):
        await anon_client.post(API, json={"device_id": "comm-1", "code": "0000"})
    assert (await anon_client.post(API, json={"device_id": "comm-2", "code": "4862"})).status_code == 204


async def test_the_admin_brake_is_not_touched(anon_client, db):
    await make_device(db, "comm-1", login_code="3751")
    for _ in range(LOGIN_MAX_FAILURES):
        await anon_client.post(API, json={"device_id": "comm-1", "code": "0000"})
    response = await anon_client.post("/api/v1/auth/login", json={"password": TEST_PASSWORD})
    assert response.status_code == 204


async def test_login_off_still_gives_a_player_cookie(open_client, db):
    await make_device(db, "comm-1", login_code="3751")
    response = await open_client.post(API, json={"device_id": "comm-1", "code": "3751"})
    assert response.status_code == 204
    assert (await open_client.get("/api/v1/auth/me")).json()["role"] == "player"
    assert (await open_client.get("/api/v1/devices")).status_code == 403


@pytest.mark.parametrize(
    "body",
    [
        {"device_id": "comm-1", "code": "375"},
        {"device_id": "comm-1", "code": "37510"},
        {"device_id": "comm-1", "code": "37a1"},
        {"device_id": "Comm 1", "code": "3751"},
        {"device_id": "comm-1"},
        {"device_id": "comm-1", "code": "3751", "extra": 1},
    ],
    ids=["three", "five", "letter", "bad-id", "no-code", "extra"],
)
async def test_code_must_be_four_digits(anon_client, body):
    assert (await anon_client.post(API, json=body)).status_code == 422


def test_openapi_documents_the_error_codes():
    operation = app.openapi()["paths"][API]["post"]
    assert {"204", "401", "404", "422", "429"} <= set(operation["responses"])
    assert "501" not in operation["responses"]
