"""Contract of /api/v1/play-area: the success status of every endpoint, the cookie, the OpenAPI contract.

The rules and every row of the error code table are tested in test_play_area.py and test_places.py.

Every endpoint needs the session cookie: without it 401 "Log opnieuw in" (error code table, build plan).
"""

import httpx
import pytest

from tests.factories import (
    NOMINATIM_SAMPLE,
    OVERPASS_SAMPLE,
    PDOK_SAMPLE,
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
    """PDOK, Nominatim and Overpass, mocked: no test goes online."""
    if "locatieserver" in request.url.path:
        return httpx.Response(200, json=PDOK_SAMPLE)
    if "/search" in request.url.path:
        return httpx.Response(200, json=NOMINATIM_SAMPLE)
    return httpx.Response(200, json=OVERPASS_SAMPLE)


@pytest.fixture(autouse=True)
def osm_services(mock_http):
    mock_http(_osm_service)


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
    # Sprint 2: an OSM place is dismissed instead of refused, so DELETE has no 409 any more
    assert set(paths[f"{API}/places/{{place_id}}"]["delete"]["responses"]) >= {"204", "404"}
    assert "409" not in paths[f"{API}/places/{{place_id}}"]["delete"]["responses"]
    assert set(paths[f"{API}/places/fetch-osm"]["post"]["responses"]) >= {"200", "409", "502"}
    assert set(paths[f"{API}/geocode"]["get"]["responses"]) >= {"200", "422", "502"}
    get_schema = paths[API]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
    assert get_schema["$ref"].endswith("/PlayAreaRead")
    # Sprint 2 (fundament): the new fields and error codes
    assert set(paths[API]["put"]["responses"]) >= {"200", "422"}
    assert set(paths[f"{API}/places/{{place_id}}"]["patch"]["responses"]) >= {"200", "404", "422"}
    schemas = (await client.get("/openapi.json")).json()["components"]["schemas"]
    assert set(schemas["PlayAreaRead"]["properties"]) >= {
        "address",
        "base",
        "radius_m",
        "warning_margin_m",
        "warning_radius_m",
        "has_map_layers",
        "osm_fetched_at",
        "yard_features",
    }
    assert set(schemas["PlaceRead"]["properties"]) >= {"number", "distance_m", "direction", "bearing_deg"}
    assert set(schemas["PlaceUpdate"]["properties"]) == {"name", "enabled", "kind", "lat", "lon"}


async def test_patch_refuses_explicit_null(client):
    """PATCH semantics: a left-out field stays as it is, an explicit null is 422."""
    for body in ({"name": None}, {"enabled": None}, {"name": ""}):
        response = await client.patch(f"{API}/places/1", json=body)
        assert response.status_code == 422, body


async def test_put_refuses_explicit_null(client):
    """PATCH semantics of PUT: `boundary`, `name`, `radius_m` and `warning_margin_m` may not be null."""
    for body in ({"boundary": None}, {"name": None}, {"radius_m": None}, {"warning_margin_m": None}):
        assert (await client.put(API, json=body)).status_code == 422, body


async def test_geocode_needs_three_characters(client):
    assert (await client.get(f"{API}/geocode", params={"q": "ab"})).status_code == 422
