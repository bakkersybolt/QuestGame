"""Contract of /api/v1/play-area/yard-features (track B): cookie, OpenAPI contract, stubs (501).

Track B replaces the 501 checks with the success statuses (200, 201, 200, 204) when the routes are built.
"""

import pytest

API = "/api/v1/play-area/yard-features"
TREE = {"kind": "tree", "geometry": {"type": "Point", "coordinates": [5.121, 52.0905]}}

ENDPOINTS = [
    ("GET", API, None),
    ("POST", API, TREE),
    ("PATCH", f"{API}/1", {"label": "De grote eik"}),
    ("DELETE", f"{API}/1", None),
]
IDS = [f"{method} {path.removeprefix(API) or '/'}" for method, path, _ in ENDPOINTS]


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_stub_answers_501(client, method, path, body):
    response = await client.request(method, path, json=body)
    assert response.status_code == 501, response.text


@pytest.mark.parametrize(("method", "path", "body"), ENDPOINTS, ids=IDS)
async def test_endpoint_needs_the_cookie(anon_client, method, path, body):
    response = await anon_client.request(method, path, json=body)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


async def test_invalid_input_is_422_already(client):
    """The schema checks geometry against kind, also in the stub."""
    body = {"kind": "path", "geometry": TREE["geometry"]}
    assert (await client.post(API, json=body)).status_code == 422


async def test_openapi_has_the_contract(client):
    paths = (await client.get("/openapi.json")).json()["paths"]
    assert set(paths[API]["get"]["responses"]) >= {"200"}
    assert set(paths[API]["post"]["responses"]) >= {"201", "409", "422"}
    item = paths[f"{API}/{{feature_id}}"]
    assert set(item["patch"]["responses"]) >= {"200", "404", "422"}
    assert set(item["delete"]["responses"]) >= {"204", "404"}
    schema = paths[API]["post"]["responses"]["201"]["content"]["application/json"]["schema"]
    assert schema["$ref"].endswith("/YardFeatureRead")
