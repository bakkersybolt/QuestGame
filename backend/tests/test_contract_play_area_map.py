"""Contract of the game map routes (track A): cookie, OpenAPI contract and, for now, the stubs (501).

Track A replaces the 501 checks with the success statuses (200) when the routes are built.
"""

import pytest

API = "/api/v1/play-area"

ENDPOINTS = [
    ("POST", f"{API}/map/refresh"),
    ("GET", f"{API}/map.svg"),
    ("GET", f"{API}/playfield.json"),
]
IDS = [f"{method} {path.removeprefix(API)}" for method, path in ENDPOINTS]


@pytest.mark.parametrize(("method", "path"), ENDPOINTS, ids=IDS)
async def test_stub_answers_501(client, method, path):
    response = await client.request(method, path)
    assert response.status_code == 501, response.text


@pytest.mark.parametrize(("method", "path"), ENDPOINTS, ids=IDS)
async def test_endpoint_needs_the_cookie(anon_client, method, path):
    response = await anon_client.request(method, path)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


async def test_openapi_has_the_contract(client):
    paths = (await client.get("/openapi.json")).json()["paths"]
    refresh = paths[f"{API}/map/refresh"]["post"]["responses"]
    assert set(refresh) >= {"200", "409", "502"}
    assert refresh["200"]["content"]["application/json"]["schema"]["$ref"].endswith("/MapRefreshResult")
    svg = paths[f"{API}/map.svg"]["get"]["responses"]
    assert set(svg) >= {"200", "409"}
    assert "image/svg+xml" in svg["200"]["content"]
    playfield = paths[f"{API}/playfield.json"]["get"]["responses"]
    assert set(playfield) >= {"200", "409"}
    assert playfield["200"]["content"]["application/json"]["schema"]["$ref"].endswith("/Playfield")
