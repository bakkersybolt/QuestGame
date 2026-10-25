"""Places: fetch from OSM (Overpass mocked, never online), add own places, switch on/off, rename, delete."""

import httpx
import pytest
from sqlalchemy import func, select

from app.models.play_area import Place
from app.schemas.play_area import PlaceKind
from app.services import play_area as service
from app.services.osm_places import OsmPlace
from tests.factories import OVERPASS_SAMPLE, POINT_INSIDE, POINT_OUTSIDE, make_place, make_play_area

API = "/api/v1/play-area"
OVERPASS_FAILED = "De plekken konden niet worden opgehaald, probeer het later opnieuw"


def overpass(data=OVERPASS_SAMPLE):
    return lambda _: httpx.Response(200, json=data)


async def count_places(db) -> int:
    return await db.scalar(select(func.count()).select_from(Place))


# --- POST /play-area/places/fetch-osm -----------------------------------------------------------------


async def test_fetch_osm_adds_the_places_inside(client, db, mock_http):
    await make_play_area(db)
    seen = mock_http(overpass())
    response = await client.post(f"{API}/places/fetch-osm")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["added"] == 3
    # The unnamed tree is not wanted, the fountain lies outside the boundary
    assert sorted((p["name"], p["kind"], p["osm_id"]) for p in body["places"]) == [
        ("Bankje", "bench", "node/2001"),
        ("De Oude Linde", "tree", "node/3001"),
        ("Speeltuin De Wilg", "playground", "way/1001"),
    ]
    assert all(p["source"] == "osm" and p["enabled"] for p in body["places"])
    assert len(seen) == 1


async def test_fetch_osm_again_adds_no_duplicates_and_keeps_changes(client, db, mock_http):
    play_area = await make_play_area(db)
    own = await make_place(db, play_area, name="Eigen boom")
    mock_http(overpass())
    first = (await client.post(f"{API}/places/fetch-osm")).json()
    bench = next(p for p in first["places"] if p["osm_id"] == "node/2001")
    await client.patch(f"{API}/places/{bench['id']}", json={"name": "Rustbank", "enabled": False})

    second = (await client.post(f"{API}/places/fetch-osm")).json()
    assert second["added"] == 0
    assert len(second["places"]) == 4
    assert await count_places(db) == 4
    again = next(p for p in second["places"] if p["osm_id"] == "node/2001")
    assert (again["name"], again["enabled"]) == ("Rustbank", False)
    assert own.id in {p["id"] for p in second["places"]}


async def test_fetch_osm_adds_only_the_new_ones(client, db, mock_http):
    play_area = await make_play_area(db)
    await make_place(db, play_area, name="Al bekend", kind="bench", source="osm", osm_id="node/2001")
    mock_http(overpass())
    body = (await client.post(f"{API}/places/fetch-osm")).json()
    assert body["added"] == 2
    assert sorted(p["osm_id"] for p in body["places"]) == ["node/2001", "node/3001", "way/1001"]


async def test_fetch_osm_adds_at_most_100(client, db, mock_http):
    await make_play_area(db)
    benches = {
        "elements": [
            {
                "type": "node",
                "id": i,
                "lat": 52.0899 + i * 0.00001,
                "lon": 5.1201,
                "tags": {"amenity": "bench"},
            }
            for i in range(130)
        ]
    }
    mock_http(overpass(benches))
    first = (await client.post(f"{API}/places/fetch-osm")).json()
    assert first["added"] == 100
    assert len(first["places"]) == 100
    second = (await client.post(f"{API}/places/fetch-osm")).json()
    assert second["added"] == 30
    assert await count_places(db) == 130


async def test_fetch_osm_without_boundary_is_409_and_does_not_call_overpass(client, db, mock_http):
    await make_play_area(db, boundary=None)
    seen = mock_http(overpass())
    response = await client.post(f"{API}/places/fetch-osm")
    assert response.status_code == 409
    assert response.json()["detail"] == "Teken eerst je speelveld"
    assert seen == []


async def test_fetch_osm_on_a_fresh_install_is_409(client):
    """No play area row yet (as right after startup without data): it is created, without boundary."""
    response = await client.post(f"{API}/places/fetch-osm")
    assert response.status_code == 409


def _timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("too slow", request=request)


@pytest.mark.parametrize(
    "handler",
    [
        lambda _: httpx.Response(504, text="Gateway Timeout"),
        lambda _: httpx.Response(200, text="<html/>"),
        _timeout,
    ],
    ids=["504", "no-json", "timeout"],
)
async def test_fetch_osm_failure_is_502_and_adds_nothing(client, db, handler, mock_http):
    await make_play_area(db)
    mock_http(handler)
    response = await client.post(f"{API}/places/fetch-osm")
    assert response.status_code == 502
    assert response.json()["detail"] == OVERPASS_FAILED
    assert await count_places(db) == 0


async def test_merge_skips_duplicates_in_one_answer(db):
    await make_play_area(db)
    play_area = await service.get_play_area(db)
    twice = [OsmPlace("node/1", "Bankje", PlaceKind.BENCH, **POINT_INSIDE)] * 2
    outside = [OsmPlace("node/2", "Bankje", PlaceKind.BENCH, **POINT_OUTSIDE)]
    assert len(service.merge_osm_places(play_area, twice + outside)) == 1


# --- POST /play-area/places ---------------------------------------------------------------------------


async def test_create_place_inside(client, db):
    await make_play_area(db)
    response = await client.post(f"{API}/places", json={"name": "De grote eik", **POINT_INSIDE})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body == {
        "id": body["id"],
        "name": "De grote eik",
        "kind": "custom",
        "lat": POINT_INSIDE["lat"],
        "lon": POINT_INSIDE["lon"],
        "source": "custom",
        "osm_id": None,
        "enabled": True,
        "user_edited": False,
        "number": 1,
        "distance_m": body["distance_m"],
        "direction": body["direction"],
        "bearing_deg": body["bearing_deg"],
    }
    places = (await client.get(API)).json()["places"]
    assert [p["id"] for p in places] == [body["id"]]


async def test_create_place_outside_is_422(client, db):
    await make_play_area(db)
    response = await client.post(f"{API}/places", json={"name": "Ver weg", **POINT_OUTSIDE})
    assert response.status_code == 422
    assert response.json()["detail"] == "Deze plek ligt buiten het speelveld"
    assert await count_places(db) == 0


async def test_create_place_without_boundary_is_409(client, db):
    await make_play_area(db, boundary=None)
    response = await client.post(f"{API}/places", json={"name": "De grote eik", **POINT_INSIDE})
    assert response.status_code == 409
    assert response.json()["detail"] == "Teken eerst je speelveld"


@pytest.mark.parametrize(
    "body",
    [
        {"name": "", **POINT_INSIDE},
        {"name": "x" * 101, **POINT_INSIDE},
        {**POINT_INSIDE},
        {"name": "Eik", "lat": POINT_INSIDE["lat"]},
        {"name": "Eik", "lat": 91, "lon": 5.12},
        {"name": "Eik", **POINT_INSIDE, "kind": "bench"},
        {"name": "Eik", **POINT_INSIDE, "source": "osm"},
    ],
    ids=["empty-name", "long-name", "no-name", "no-lon", "lat-range", "kind", "source"],
)
async def test_create_place_refuses_invalid_input(client, db, body):
    await make_play_area(db)
    assert (await client.post(f"{API}/places", json=body)).status_code == 422


# --- PATCH /play-area/places/{id} ---------------------------------------------------------------------


async def test_patch_renames_and_keeps_enabled(client, db):
    place = await make_place(db, await make_play_area(db), enabled=False, lat=52.1, lon=5.13)
    response = await client.patch(f"{API}/places/{place.id}", json={"name": "Nieuwe naam"})
    assert response.status_code == 200
    assert (response.json()["name"], response.json()["enabled"]) == ("Nieuwe naam", False)


async def test_patch_switches_off_and_on_and_keeps_name(client, db):
    place = await make_place(db, await make_play_area(db), source="osm", kind="bench", osm_id="node/9")
    off = await client.patch(f"{API}/places/{place.id}", json={"enabled": False})
    assert (off.status_code, off.json()["enabled"], off.json()["name"]) == (200, False, "De grote eik")
    on = await client.patch(f"{API}/places/{place.id}", json={"enabled": True})
    assert (on.status_code, on.json()["enabled"]) == (200, True)
    assert (await client.get(API)).json()["places"][0]["enabled"] is True


async def test_patch_switching_on_outside_is_422(client, db):
    place = await make_place(db, await make_play_area(db), enabled=False, **POINT_OUTSIDE)
    response = await client.patch(f"{API}/places/{place.id}", json={"enabled": True, "name": "Ander"})
    assert response.status_code == 422
    assert response.json()["detail"] == "Deze plek ligt buiten het speelveld"
    body = (await client.get(API)).json()["places"][0]
    assert (body["enabled"], body["name"]) == (False, "De grote eik")


async def test_patch_outside_place_can_be_renamed_and_switched_off(client, db):
    place = await make_place(db, await make_play_area(db), enabled=False, **POINT_OUTSIDE)
    response = await client.patch(f"{API}/places/{place.id}", json={"enabled": False, "name": "Ver weg"})
    assert response.status_code == 200


async def test_patch_unknown_place_is_404(client, db):
    await make_play_area(db)
    response = await client.patch(f"{API}/places/999", json={"enabled": False})
    assert response.status_code == 404
    assert response.json()["detail"] == "Niet gevonden"


@pytest.mark.parametrize(
    "body",
    [{"name": None}, {"enabled": None}, {"name": ""}, {"name": "x" * 101}, {"source": "osm"}, {"lat": 52.09}],
    ids=["null-name", "null-enabled", "empty-name", "long-name", "unknown-field", "lat-only"],
)
async def test_patch_refuses_invalid_input(client, db, body):
    place = await make_place(db, await make_play_area(db))
    assert (await client.patch(f"{API}/places/{place.id}", json=body)).status_code == 422


async def test_patch_with_nothing_changes_nothing(client, db):
    place = await make_place(db, await make_play_area(db))
    response = await client.patch(f"{API}/places/{place.id}", json={})
    assert (response.status_code, response.json()["name"], response.json()["enabled"]) == (
        200,
        place.name,
        True,
    )


NEW_SPOT = {"lat": 52.0910, "lon": 5.1220}


async def test_patch_moves_a_place_inside_and_returns_it_with_number(client, db):
    place = await make_place(db, await make_play_area(db))
    response = await client.patch(f"{API}/places/{place.id}", json=NEW_SPOT)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["lat"], body["lon"], body["number"]) == (NEW_SPOT["lat"], NEW_SPOT["lon"], 1)
    # An own place is never "user_edited": that flag only protects OSM places from a new proposal
    assert body["user_edited"] is False


@pytest.mark.parametrize("enabled", [True, False], ids=["enabled", "disabled"])
async def test_patch_moving_outside_is_422(client, db, enabled):
    """Error code table: PATCH 422 - moving outside the polygon, also for a disabled place."""
    place = await make_place(db, await make_play_area(db), enabled=enabled)
    response = await client.patch(f"{API}/places/{place.id}", json={**POINT_OUTSIDE, "name": "Weg"})
    assert response.status_code == 422
    assert response.json()["detail"] == "Deze plek ligt buiten het speelveld"
    await db.refresh(place)
    assert (place.lat, place.lon, place.name) == (POINT_INSIDE["lat"], POINT_INSIDE["lon"], "De grote eik")


async def test_patch_moving_an_outside_place_back_inside_and_on(client, db):
    place = await make_place(db, await make_play_area(db), enabled=False, **POINT_OUTSIDE)
    response = await client.patch(f"{API}/places/{place.id}", json={**NEW_SPOT, "enabled": True})
    assert response.status_code == 200, response.text
    assert response.json()["enabled"] is True


async def test_patch_changes_the_kind(client, db):
    place = await make_place(db, await make_play_area(db))
    body = (await client.patch(f"{API}/places/{place.id}", json={"kind": "flagpole"})).json()
    assert body["kind"] == "flagpole"


@pytest.mark.parametrize(
    "change",
    [{"name": "Rustbank"}, {"kind": "picnic_table"}, NEW_SPOT],
    ids=["name", "kind", "move"],
)
async def test_patch_on_an_osm_place_sets_user_edited(client, db, change):
    place = await make_place(db, await make_play_area(db), source="osm", kind="bench", osm_id="node/7")
    body = (await client.patch(f"{API}/places/{place.id}", json=change)).json()
    assert body["user_edited"] is True
    await db.refresh(place)
    assert place.user_edited is True


@pytest.mark.parametrize(
    "change",
    [{"enabled": False}, {}, {"lat": POINT_INSIDE["lat"], "lon": POINT_INSIDE["lon"]}],
    ids=["switch-off", "nothing", "same-position"],
)
async def test_patch_on_an_osm_place_without_edit_keeps_user_edited_off(client, db, change):
    place = await make_place(db, await make_play_area(db), source="osm", kind="bench", osm_id="node/7")
    body = (await client.patch(f"{API}/places/{place.id}", json=change)).json()
    assert body["user_edited"] is False


async def test_patch_refuses_an_unknown_kind(client, db):
    place = await make_place(db, await make_play_area(db))
    assert (await client.patch(f"{API}/places/{place.id}", json={"kind": "rocket"})).status_code == 422


# --- DELETE /play-area/places/{id} --------------------------------------------------------------------


async def test_delete_own_place(client, db):
    place = await make_place(db, await make_play_area(db))
    response = await client.delete(f"{API}/places/{place.id}")
    assert response.status_code == 204
    assert response.content == b""
    assert await count_places(db) == 0


async def test_delete_osm_place_dismisses_it(client, db):
    """An OSM place is not deleted but dismissed: never returned, and a second DELETE or PATCH is 404."""
    place = await make_place(db, await make_play_area(db), source="osm", kind="bench", osm_id="node/1")
    response = await client.delete(f"{API}/places/{place.id}")
    assert (response.status_code, response.content) == (204, b"")
    assert await count_places(db) == 1
    await db.refresh(place)
    assert (place.dismissed, place.enabled) == (True, False)
    assert (await client.get(API)).json()["places"] == []
    # Error code table: DELETE 404 when already dismissed; PATCH 404 on a dismissed place
    assert (await client.delete(f"{API}/places/{place.id}")).status_code == 404
    assert (await client.patch(f"{API}/places/{place.id}", json={"enabled": True})).status_code == 404


async def test_fetch_osm_does_not_bring_a_dismissed_place_back(client, db, mock_http):
    await make_play_area(db)
    mock_http(overpass())
    first = (await client.post(f"{API}/places/fetch-osm")).json()
    bench = next(p for p in first["places"] if p["osm_id"] == "node/2001")
    assert (await client.delete(f"{API}/places/{bench['id']}")).status_code == 204
    second = (await client.post(f"{API}/places/fetch-osm")).json()
    assert second["added"] == 0
    assert "node/2001" not in {p["osm_id"] for p in second["places"]}


async def test_delete_unknown_place_is_404(client, db):
    await make_play_area(db)
    response = await client.delete(f"{API}/places/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Niet gevonden"


async def test_place_of_another_play_area_is_not_found(client, db):
    """There is only one play area; a stray place of another row is never touched."""
    await make_play_area(db)
    stray = await make_place(db, await make_play_area(db, name="Ander"))
    assert (await client.patch(f"{API}/places/{stray.id}", json={"enabled": False})).status_code == 404
    assert (await client.delete(f"{API}/places/{stray.id}")).status_code == 404
