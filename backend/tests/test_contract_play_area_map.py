"""Contract of the game map routes (track A): cookie, the error code table and the OpenAPI contract."""

import httpx
import pytest

from app.core.config import settings
from tests.factories import OVERPASS_MEENSCHARWEG, make_meenscharweg, make_play_area

API = "/api/v1/play-area"

ENDPOINTS = [
    ("POST", f"{API}/map/refresh"),
    ("GET", f"{API}/map.svg"),
    ("GET", f"{API}/playfield.json"),
]
IDS = [f"{method} {path.removeprefix(API)}" for method, path in ENDPOINTS]


@pytest.mark.parametrize(("method", "path"), ENDPOINTS, ids=IDS)
async def test_without_boundary_409(client, db, mock_http, method, path):
    await make_play_area(db, boundary=None)
    requests = mock_http(lambda _: httpx.Response(200, json=OVERPASS_MEENSCHARWEG))
    response = await client.request(method, path)
    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "Teken eerst je speelveld"
    assert requests == []


@pytest.mark.parametrize(("method", "path"), ENDPOINTS, ids=IDS)
async def test_success_200(client, db, mock_http, method, path):
    await make_meenscharweg(db)
    mock_http(lambda _: httpx.Response(200, json=OVERPASS_MEENSCHARWEG))
    response = await client.request(method, path)
    assert response.status_code == 200, response.text


async def test_map_svg_media_type(client, db):
    await make_meenscharweg(db)
    response = await client.get(f"{API}/map.svg")
    assert response.headers["content-type"].startswith("image/svg+xml")
    assert response.text.startswith("<svg")


async def test_refresh_502_when_all_overpass_servers_fail(client, db, mock_http, monkeypatch):
    monkeypatch.setattr(settings, "OVERPASS_URLS", ["https://a.test/api", "https://b.test/api"])
    await make_meenscharweg(db)
    requests = mock_http(lambda _: httpx.Response(504))
    response = await client.post(f"{API}/map/refresh")
    assert response.status_code == 502
    assert response.json()["detail"] == "De kaart kon niet worden opgehaald, probeer het later opnieuw"
    assert [r.url.host for r in requests] == ["a.test", "b.test"]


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
