"""Contract of /api/v1/play-area: the success status of every endpoint, the cookie, the OpenAPI contract.

The rules and every row of the error code table are tested in test_play_area.py and test_places.py.

Every endpoint needs the session cookie: without it 401 "Log opnieuw in" (error code table, build plan).
"""

import httpx
import pytest

from app.main import app
from app.services.geocoding import get_http_client, nominatim_limiter
from tests.factories import (
    NOMINATIM_SAMPLE,
    OVERPASS_SAMPLE,
    POINT_INSIDE,
    make_place,
    make_play_area,
    square,
)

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


SUCCESS = [200, 200, 200, 200, 201, 200, 204]


def _osm_service(request: httpx.Request) -> httpx.Response:
    """Nominatim and Overpass, mocked: no test goes online."""
    if "/search" in request.url.path:
        return httpx.Response(200, json=NOMINATIM_SAMPLE)
    return httpx.Response(200, json=OVERPASS_SAMPLE)


@pytest.fixture(autouse=True)
def offline():
    async def override():
        async with httpx.AsyncClient(transport=httpx.MockTransport(_osm_service)) as http:
            yield http

    nominatim_limiter.reset()
    app.dependency_overrides[get_http_client] = override
    yield
    nominatim_limiter.reset()


@pytest.mark.parametrize(
    ("method", "path", "body", "expected"),
    [(*e, s) for e, s in zip(ENDPOINTS, SUCCESS, strict=True)],
    ids=IDS,
)
async def test_endpoint_succeeds(client, db, method, path, body, expected):
    # Place 1 is an own place inside the boundary, so PATCH and DELETE find it
    place = await make_place(db, await make_play_area(db))
    assert place.id == 1
    response = await client.request(method, path, json=body)
    assert response.status_code == expected, response.text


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
    """PATCH semantics: a left-out field stays as it is, an explicit null is 422."""
    for body in ({"name": None}, {"enabled": None}, {"name": ""}):
        response = await client.patch(f"{API}/places/1", json=body)
        assert response.status_code == 422, body


async def test_geocode_needs_three_characters(client):
    assert (await client.get(f"{API}/geocode", params={"q": "ab"})).status_code == 422
