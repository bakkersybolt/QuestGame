"""Contract of /api/v1/player (owner: track A): who may, the success cases, validation, the OpenAPI contract.
What the reset does is in test_onboarding.py."""

import pytest

from app.main import app
from tests.conftest import player_cookie

API = "/api/v1/player"

ENDPOINTS = [
    ("GET", API, None),
    ("PUT", API, {"name": "Sam", "age": 9}),
]
IDS = [f"{method} {path.removeprefix(API) or '/'}" for method, path, _ in ENDPOINTS]


WITH_STATUS = [(*endpoint, status) for endpoint, status in zip(ENDPOINTS, [200, 200], strict=True)]
PLAYER_FIELDS = {"id", "name", "age", "comm_energy", "buddy_element", "onboarded_at"}


@pytest.mark.parametrize(("method", "path", "body", "expected"), WITH_STATUS, ids=IDS)
async def test_the_player_may(player_client, method, path, body, expected):
    response = await player_client.request(method, path, json=body)
    assert response.status_code == expected, response.text
    if expected == 200:
        assert set(response.json()) == PLAYER_FIELDS
        assert response.json()["id"] == player_client.player_id


@pytest.mark.parametrize(("method", "path", "body", "expected"), WITH_STATUS, ids=IDS)
async def test_the_admin_may(client, method, path, body, expected):
    assert (await client.request(method, path, json=body)).status_code == expected


async def test_only_the_admin_may_reset_the_onboarding(client, player_client):
    assert (await client.post(f"{API}/reset-onboarding")).status_code == 204
    response = await player_client.post(f"{API}/reset-onboarding")
    assert response.status_code == 403
    assert response.json()["detail"] == "Dit mag alleen de beheerder"


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_cookie_of_a_player_that_is_gone_is_401(anon_client, method, path, body):
    anon_client.cookies.set("questgame_session", player_cookie(999))
    response = await anon_client.request(method, path, json=body)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_endpoint_needs_the_cookie(anon_client, method, path, body):
    response = await anon_client.request(method, path, json=body)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", "age": 9},
        {"name": "   ", "age": 9},
        {"name": "x" * 51, "age": 9},
        {"name": "Sam", "age": 5},
        {"name": "Sam", "age": 15},
        {"age": 9},
    ],
    ids=["empty", "spaces", "too-long", "too-young", "too-old", "no-name"],
)
async def test_put_validates_name_and_age(player_client, body):
    assert (await player_client.put(API, json=body)).status_code == 422


def test_openapi_documents_the_error_codes():
    paths = app.openapi()["paths"]
    assert "422" in paths[API]["put"]["responses"]
    assert "204" in paths[f"{API}/reset-onboarding"]["post"]["responses"]
    assert "501" not in paths[API]["get"]["responses"]
