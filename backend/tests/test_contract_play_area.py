"""Contract of /api/v1/play-area (fase 1: stubs). Track A replaces the 501 expectations by real behavior.

Every endpoint needs the session cookie: without it 401 "Log opnieuw in" (error code table, build plan).
"""

import pytest

from tests.factories import POINT_INSIDE, square

API = "/api/v1/play-area"

ENDPOINTS = [
    ("GET", API, None),
    ("PUT", API, {"name": "Speelveld", "boundary": square()}),
    ("GET", f"{API}/geocode?q=Domplein", None),
    ("POST", f"{API}/places/fetch-osm", None),
    ("POST", f"{API}/places", {"name": "De grote eik", **POINT_INSIDE}),
    ("PATCH", f"{API}/places/1", {"enabled": False}),
    ("DELETE", f"{API}/places/1", None),
]
IDS = [f"{method} {path.removeprefix(API) or '/'}" for method, path, _ in ENDPOINTS]


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_endpoint_is_a_stub(client, method, path, body):
    response = await client.request(method, path, json=body)
    assert response.status_code == 501, response.text


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_endpoint_needs_the_cookie(anon_client, method, path, body):
    response = await anon_client.request(method, path, json=body)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


async def test_openapi_has_the_contract(client):
    """Response models and error codes are fixed now, so the frontend types can be generated."""
    paths = (await client.get("/openapi.json")).json()["paths"]
    assert set(paths[f"{API}/places"]["post"]["responses"]) >= {"201", "409", "422"}
    assert set(paths[f"{API}/places/{{place_id}}"]["delete"]["responses"]) >= {"204", "404", "409"}
    assert set(paths[f"{API}/places/fetch-osm"]["post"]["responses"]) >= {"200", "409", "502"}
    assert set(paths[f"{API}/geocode"]["get"]["responses"]) >= {"200", "422", "502"}
    get_schema = paths[API]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
    assert get_schema["$ref"].endswith("/PlayAreaRead")


async def test_patch_refuses_explicit_null(client):
    """PATCH semantics: a left-out field stays as it is, an explicit null is 422 (before the stub runs)."""
    for body in ({"name": None}, {"enabled": None}, {"name": ""}):
        response = await client.patch(f"{API}/places/1", json=body)
        assert response.status_code == 422, body


async def test_geocode_needs_three_characters(client):
    assert (await client.get(f"{API}/geocode", params={"q": "ab"})).status_code == 422
