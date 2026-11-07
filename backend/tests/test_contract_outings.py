"""Contract of GET /api/v1/outings, GET /api/v1/outings/{id} and POST /api/v1/outings/{id}/evaluate (owner:
track A). The foundation expects 501 for the admin; track A replaces those tests with the success cases and
the rows of the error code table (404, 409, 422)."""

import pytest

from app.main import app

ENDPOINTS = [
    ("GET", "/api/v1/outings"),
    ("GET", "/api/v1/outings/1"),
    ("POST", "/api/v1/outings/1/evaluate"),
]


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_stub_answers_501_for_the_admin(client, method, path):
    assert (await client.request(method, path)).status_code == 501


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_player_gets_403(player_client, method, path):
    response = await player_client.request(method, path)
    assert response.status_code == 403
    assert response.json()["detail"] == "Dit mag alleen de beheerder"


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_endpoint_needs_the_cookie(anon_client, method, path):
    response = await anon_client.request(method, path)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


@pytest.mark.parametrize("query", ["limit=101", "limit=0", "offset=-1"])
async def test_list_refuses_invalid_paging_with_422(client, query):
    assert (await client.get(f"/api/v1/outings?{query}")).status_code == 422


def test_openapi_documents_the_error_codes():
    paths = app.openapi()["paths"]
    listing = paths["/api/v1/outings"]["get"]
    detail = paths["/api/v1/outings/{outing_id}"]["get"]["responses"]
    evaluate = paths["/api/v1/outings/{outing_id}/evaluate"]["post"]["responses"]
    assert {"200", "422"} <= set(listing["responses"])
    assert {"200", "404"} <= set(detail)
    assert {"200", "404", "409"} <= set(evaluate)
    parameters = {p["name"]: p for p in listing["parameters"]}
    assert parameters["limit"]["schema"]["maximum"] == 100
    assert parameters["limit"]["schema"]["default"] == 20
    assert set(parameters) == {"limit", "offset", "device"}


def test_openapi_schemas_of_the_answers():
    schemas = app.openapi()["components"]["schemas"]
    assert set(schemas["OutingList"]["properties"]) == {"items", "total"}
    assert {"result", "timeline", "chunks_received", "quest"} <= set(schemas["OutingRead"]["properties"])
    assert schemas["OutingStatus"]["enum"] == ["receiving", "closed", "evaluated"]
    assert set(schemas["Requirement"]["enum"]) == {
        "runs",
        "still_seconds",
        "outdoor_seconds",
        "target_distance_m",
    }
