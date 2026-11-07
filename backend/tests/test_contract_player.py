"""Contract of /api/v1/player (owner: track A): who may, validation, the OpenAPI contract. The foundation
expects 501; track A replaces the 501 tests with the success cases (200, 200, 204)."""

import pytest

from app.main import app

API = "/api/v1/player"

ENDPOINTS = [
    ("GET", API, None),
    ("PUT", API, {"name": "Sam", "age": 9}),
    ("POST", f"{API}/reset-onboarding", None),
]
IDS = [f"{method} {path.removeprefix(API) or '/'}" for method, path, _ in ENDPOINTS]


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_stub_answers_501_for_the_player(player_client, method, path, body):
    assert (await player_client.request(method, path, json=body)).status_code == 501


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_stub_answers_501_for_the_admin(client, method, path, body):
    assert (await client.request(method, path, json=body)).status_code == 501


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
