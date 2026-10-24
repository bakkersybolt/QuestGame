"""GET/PUT /play-area and the address search GET /play-area/geocode (Nominatim mocked, never online)."""

import httpx
import pytest
from sqlalchemy import func, select

from app.core.config import settings
from app.main import app
from app.models.play_area import Place, PlayArea
from app.services.geocoding import get_http_client, nominatim_limiter
from tests.factories import (
    NOMINATIM_SAMPLE,
    POINT_INSIDE,
    SQUARE_CENTER,
    make_place,
    make_play_area,
    square,
)

API = "/api/v1/play-area"


def mock_http(handler) -> None:
    async def override():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            yield http

    app.dependency_overrides[get_http_client] = override


def _offline(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"unexpected request to {request.url}")


@pytest.fixture(autouse=True)
def offline():
    """No test goes online; a test that needs Nominatim installs its own mock."""
    nominatim_limiter.reset()
    mock_http(_offline)
    yield
    nominatim_limiter.reset()


# --- GET /play-area -----------------------------------------------------------------------------------


async def test_get_creates_the_play_area_without_boundary(client, db):
    response = await client.get(API)
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Speelveld"
    assert body["boundary"] is None
    assert (body["center_lat"], body["center_lon"]) == (
        settings.DEFAULT_CENTER_LAT,
        settings.DEFAULT_CENTER_LON,
    )
    assert body["places"] == []
    await client.get(API)
    assert await db.scalar(select(func.count()).select_from(PlayArea)) == 1


async def test_get_returns_boundary_and_sorted_places(client, db):
    play_area = await make_play_area(db)
    off_b = await make_place(db, play_area, name="b uit", enabled=False)
    zebra = await make_place(db, play_area, name="Zebrapad")
    alpha = await make_place(db, play_area, name="appelboom")
    alpha2 = await make_place(db, play_area, name="Appelboom")
    off_a = await make_place(db, play_area, name="A uit", enabled=False)
    osm = await make_place(db, play_area, name="Bankje", kind="bench", source="osm", osm_id="node/7")

    body = (await client.get(API)).json()
    assert body["boundary"] == square()
    assert (body["center_lat"], body["center_lon"]) == (SQUARE_CENTER["lat"], SQUARE_CENTER["lon"])
    # enabled first, then name without case, then id
    assert [p["id"] for p in body["places"]] == [alpha.id, alpha2.id, osm.id, zebra.id, off_a.id, off_b.id]
    bench = next(p for p in body["places"] if p["id"] == osm.id)
    assert bench == {
        "id": osm.id,
        "name": "Bankje",
        "kind": "bench",
        "lat": POINT_INSIDE["lat"],
        "lon": POINT_INSIDE["lon"],
        "source": "osm",
        "osm_id": "node/7",
        "enabled": True,
    }


async def test_get_works_with_login_off(open_client):
    assert (await open_client.get(API)).status_code == 200


# --- PUT /play-area -----------------------------------------------------------------------------------


async def test_put_saves_name_boundary_and_centroid(client):
    await client.get(API)  # the play area without boundary, as after startup
    ring = square()["coordinates"][0][:-1]  # open ring: the backend closes it
    response = await client.put(
        API, json={"name": "Rond de Dom", "boundary": {"type": "Polygon", "coordinates": [ring]}}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["name"] == "Rond de Dom"
    assert body["boundary"] == square()
    assert body["center_lat"] == pytest.approx(SQUARE_CENTER["lat"])
    assert body["center_lon"] == pytest.approx(SQUARE_CENTER["lon"])
    assert (await client.get(API)).json()["boundary"] == square()


async def test_put_switches_places_outside_off_and_leaves_inside_off_places_off(client, db):
    play_area = await make_play_area(db)
    inside = await make_place(db, play_area, name="Binnen")
    inside_off = await make_place(db, play_area, name="Binnen uit", enabled=False)
    outside_later = await make_place(db, play_area, name="Oost", lat=52.0907, lon=5.1225)

    # A smaller boundary: the west half of the square
    smaller = {
        "type": "Polygon",
        "coordinates": [
            [[5.1200, 52.0898], [5.1215, 52.0898], [5.1215, 52.0916], [5.1200, 52.0916], [5.1200, 52.0898]]
        ],
    }
    body = (await client.put(API, json={"name": "Kleiner", "boundary": smaller})).json()
    enabled = {p["id"]: p["enabled"] for p in body["places"]}
    assert enabled == {inside.id: True, inside_off.id: False, outside_later.id: False}

    # Back to the big square: places inside are not switched on again
    body = (await client.put(API, json={"name": "Groot", "boundary": square()})).json()
    enabled = {p["id"]: p["enabled"] for p in body["places"]}
    assert enabled == {inside.id: True, inside_off.id: False, outside_later.id: False}
    assert await db.scalar(select(func.count()).select_from(Place)) == 3


@pytest.mark.parametrize(
    ("boundary", "reason"),
    [
        (
            {"type": "Polygon", "coordinates": [[[5.12, 52.09], [5.13, 52.10], [5.12, 52.09]]]},
            "3 verschillende punten",
        ),
        (
            {
                "type": "Polygon",
                "coordinates": [[[5.12, 52.09], [5.13, 52.10], [5.13, 52.09], [5.12, 52.10]]],
            },
            "snijdt zichzelf",
        ),
        (
            {"type": "Polygon", "coordinates": [[[5.0, 52.0], [5.1, 52.0], [5.1, 52.1], [5.0, 52.1]]]},
            "te groot",
        ),
        ({"type": "Polygon", "coordinates": [[[5.0, 52.0], [5.1, 52.0], [5.1, 95.0]]]}, "wereldkaart"),
        ({"type": "Polygon", "coordinates": [square()["coordinates"][0]] * 2}, "één rand"),
    ],
    ids=["two-points", "bow-tie", "too-big", "out-of-range", "hole"],
)
async def test_put_refuses_an_invalid_polygon_with_the_reason(client, db, boundary, reason):
    play_area = await make_play_area(db, boundary=None)
    response = await client.put(API, json={"name": "Speelveld", "boundary": boundary})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail.startswith("Controleer de invoer")
    assert reason in detail
    await db.refresh(play_area)
    assert play_area.boundary is None


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", "boundary": square()},
        {"name": "x" * 101, "boundary": square()},
        {"boundary": square()},
        {"name": "Speelveld"},
        {"name": "Speelveld", "boundary": None},
        {"name": "Speelveld", "boundary": {"type": "Point", "coordinates": [5.1, 52.0]}},
        {"name": "Speelveld", "boundary": {"type": "Polygon", "coordinates": [[[5.1, 52.0, 3.0]]]}},
    ],
    ids=["empty-name", "long-name", "no-name", "no-boundary", "null-boundary", "point", "3d"],
)
async def test_put_refuses_invalid_input(client, body):
    assert (await client.put(API, json=body)).status_code == 422


# --- GET /play-area/geocode ---------------------------------------------------------------------------


async def test_geocode_returns_the_results(client):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=NOMINATIM_SAMPLE)

    mock_http(handler)
    response = await client.get(f"{API}/geocode", params={"q": "Domplein"})
    assert response.status_code == 200
    assert response.json() == [
        {"display_name": "Domplein, Binnenstad, Utrecht, Nederland", "lat": 52.0907374, "lon": 5.1214209},
        {"display_name": "Lange Smeestraat, Utrecht, Nederland", "lat": 52.0894, "lon": 5.11},
    ]
    assert seen[0].url.params["q"] == "Domplein"


async def test_geocode_may_be_empty_and_stores_nothing(client, db):
    mock_http(lambda _: httpx.Response(200, json=[]))
    response = await client.get(f"{API}/geocode", params={"q": "Nergensland"})
    assert (response.status_code, response.json()) == (200, [])
    assert await db.scalar(select(func.count()).select_from(PlayArea)) == 0


def _timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectTimeout("too slow", request=request)


@pytest.mark.parametrize(
    "handler",
    [lambda _: httpx.Response(503, text="down"), lambda _: httpx.Response(200, text="not json"), _timeout],
    ids=["503", "no-json", "timeout"],
)
async def test_geocode_failure_is_502(client, handler):
    mock_http(handler)
    response = await client.get(f"{API}/geocode", params={"q": "Domplein"})
    assert response.status_code == 502
    assert response.json()["detail"] == "Het adres kon niet worden gezocht, probeer het later opnieuw"


@pytest.mark.parametrize("q", ["", "ab", "  "], ids=["empty", "two", "spaces-two"])
async def test_geocode_needs_three_characters(client, q):
    assert (await client.get(f"{API}/geocode", params={"q": q})).status_code == 422


async def test_geocode_without_q_is_422(client):
    assert (await client.get(f"{API}/geocode")).status_code == 422
