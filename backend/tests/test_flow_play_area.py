"""Flow A end to end through the API (sprint 1, phase 3): log in, draw the play area, fetch and manage places.

One test, steps 1-11 of "Fase 3 – Integratie" in the sprint 1 build plan. Overpass is mocked (`mock_http`), so
nothing goes online. Expected status codes and texts come from the error code table ("Foutcodetabel") in
`.docs/sprints/sprint-1-basis-speelveld/bouwplan.md`; a failure names the row it breaks.
"""

from typing import Any

import httpx
import pytest

from tests.conftest import TEST_PASSWORD
from tests.factories import OVERPASS_SAMPLE, POINT_INSIDE, SQUARE_CENTER, square

API = "/api/v1"
PLAY_AREA = f"{API}/play-area"
TABLE = "see the error code table in the sprint 1 build plan"

# The west part of SQUARE_UTRECHT (up to lon 5.1212): the bench (5.1205) and POINT_INSIDE (5.1210) stay
# inside, the playground (5.1215), the named tree (5.1222) and the sandpit (5.1225) fall outside.
WEST_PART: dict[str, Any] = {
    "type": "Polygon",
    "coordinates": [
        [[5.12, 52.0898], [5.1212, 52.0898], [5.1212, 52.0916], [5.12, 52.0916], [5.12, 52.0898]]
    ],
}
SANDPIT = {"lat": 52.0913, "lon": 5.1225}


def by_name(places: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {place["name"]: place for place in places}


def expect(response: httpx.Response, status: int, row: str) -> Any:
    assert response.status_code == status, f"{row}: expected {status} ({TABLE}), got {response.text}"
    return response.json() if response.content else None


async def test_flow_a_play_area(anon_client, mock_http):
    http = anon_client
    overpass = mock_http(lambda _: httpx.Response(200, json=OVERPASS_SAMPLE))

    # 1. Log in: 204 and the session cookie
    expect(await http.get(PLAY_AREA), 401, "every route without a cookie")
    expect(await http.post(f"{API}/auth/login", json={"password": TEST_PASSWORD}), 204, "POST /auth/login")
    assert expect(await http.get(f"{API}/auth/me"), 200, "GET /auth/me") == {
        "authenticated": True,
        "auth_enabled": True,
    }

    # 2. The play area exists, without a boundary and without places
    body = expect(await http.get(PLAY_AREA), 200, "GET /play-area")
    assert (body["name"], body["boundary"], body["places"]) == ("Speelveld", None, [])

    # 2a. Without a boundary nothing can be fetched or added yet, and Overpass is not called
    no_boundary = expect(await http.post(f"{PLAY_AREA}/places/fetch-osm"), 409, "fetch-osm without boundary")
    assert no_boundary["detail"] == "Teken eerst je speelveld"
    expect(
        await http.post(f"{PLAY_AREA}/places", json={"name": "Te vroeg", **POINT_INSIDE}),
        409,
        "POST /places without boundary",
    )
    assert overpass == []

    # 3. Save the boundary: the same coordinates come back and the center is the centroid
    body = expect(await http.put(PLAY_AREA, json={"name": "Speelveld", "boundary": square()}), 200, "PUT")
    assert body["boundary"] == square()
    assert body["center_lat"] == pytest.approx(SQUARE_CENTER["lat"])
    assert body["center_lon"] == pytest.approx(SQUARE_CENTER["lon"])

    # 4. Fetch places (Overpass mocked): only the wanted kinds inside the boundary
    body = expect(await http.post(f"{PLAY_AREA}/places/fetch-osm"), 200, "POST /places/fetch-osm")
    assert body["added"] == 3
    assert sorted(p["name"] for p in body["places"]) == ["Bankje", "De Oude Linde", "Speeltuin De Wilg"]
    assert len(overpass) == 1

    # 5. Fetching again adds nothing (recognized by osm_id)
    body = expect(await http.post(f"{PLAY_AREA}/places/fetch-osm"), 200, "POST /places/fetch-osm again")
    assert (body["added"], len(body["places"])) == (0, 3)

    # 6. Add two own places
    oak = expect(
        await http.post(f"{PLAY_AREA}/places", json={"name": "De grote eik", **POINT_INSIDE}),
        201,
        "POST /places",
    )
    assert (oak["kind"], oak["source"], oak["osm_id"], oak["enabled"]) == ("custom", "custom", None, True)
    sandpit = expect(
        await http.post(f"{PLAY_AREA}/places", json={"name": "Zandbak", **SANDPIT}), 201, "POST /places"
    )
    outside = expect(
        await http.post(f"{PLAY_AREA}/places", json={"name": "Ver weg", "lat": 52.1, "lon": 5.13}),
        422,
        "POST /places outside the boundary",
    )
    assert outside["detail"] == "Deze plek ligt buiten het speelveld"

    # 7. Switch an OSM place off and rename it
    places = by_name(expect(await http.get(PLAY_AREA), 200, "GET /play-area")["places"])
    bench = places["Bankje"]
    renamed = expect(
        await http.patch(f"{PLAY_AREA}/places/{bench['id']}", json={"name": "Rustbank", "enabled": False}),
        200,
        "PATCH /places/{id}",
    )
    assert (renamed["name"], renamed["enabled"], renamed["source"]) == ("Rustbank", False, "osm")

    # 8. Delete an own place: 204 without a body; then it is gone (404)
    response = await http.delete(f"{PLAY_AREA}/places/{oak['id']}")
    assert (response.status_code, response.content) == (204, b""), f"DELETE /places/{{id}}: {response.text}"
    expect(
        await http.delete(f"{PLAY_AREA}/places/{oak['id']}"), 404, "DELETE /places/{id} that does not exist"
    )

    # 9. A smaller boundary: places outside go off, places inside are not switched on again
    body = expect(await http.put(PLAY_AREA, json={"name": "Speelveld", "boundary": WEST_PART}), 200, "PUT")
    places = by_name(body["places"])
    assert {name: p["enabled"] for name, p in places.items()} == {
        "Rustbank": False,  # inside, but it was off and stays off
        "De Oude Linde": False,
        "Speeltuin De Wilg": False,
        "Zandbak": False,
    }
    switch_on = expect(
        await http.patch(f"{PLAY_AREA}/places/{sandpit['id']}", json={"enabled": True}),
        422,
        "PATCH enabled=true outside the boundary",
    )
    assert switch_on["detail"] == "Deze plek ligt buiten het speelveld"
    back_on = expect(
        await http.patch(f"{PLAY_AREA}/places/{bench['id']}", json={"enabled": True}), 200, "PATCH inside"
    )
    assert back_on["enabled"] is True
    # Enabled first (numbered), then the disabled ones by distance
    listed = expect(await http.get(PLAY_AREA), 200, "GET /play-area")["places"]
    assert (listed[0]["name"], listed[0]["number"]) == ("Rustbank", 1)
    assert all(p["number"] is None for p in listed[1:])

    # 10. An OSM place cannot be deleted, only switched off
    refused = expect(await http.delete(f"{PLAY_AREA}/places/{bench['id']}"), 409, "DELETE an OSM place")
    assert refused["detail"] == "Een plek uit OpenStreetMap kun je alleen uitzetten"

    # 11. Log out: the play area needs a cookie again
    expect(await http.post(f"{API}/auth/logout"), 204, "POST /auth/logout")
    logged_out = expect(await http.get(PLAY_AREA), 401, "every route without a cookie")
    assert logged_out["detail"] == "Log opnieuw in"
    assert len(overpass) == 2
