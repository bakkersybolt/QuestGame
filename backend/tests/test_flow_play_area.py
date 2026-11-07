"""Flow A end to end through the API (sprint 1, phase 3): log in, draw the play area and manage places.

One test, steps 1-11 of "Fase 3 – Integratie" in the sprint 1 build plan, updated for sprint 2 (step 4: the
OSM places of a proposal are seeded in the database, `map/refresh` itself is tested in test_flow_map.py;
step 10: OSM places are dismissed; 10a-c: circle and base, moving targets, yard features). Nothing goes
online. Expected status codes and texts come from the error code tables
("Foutcodetabel") of the sprint 1 and sprint 2 build plans; a failure names the row it breaks.
"""

from typing import Any

import httpx
import pytest

from app.models.play_area import Place
from tests.conftest import TEST_PASSWORD
from tests.factories import POINT_INSIDE, SQUARE_CENTER, square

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
# What a proposal on SQUARE_UTRECHT brings in (source osm)
OSM_PLACES = [
    ("Speeltuin De Wilg", "playground", "way/1001", 52.0908, 5.1215),
    ("Bankje", "bench", "node/2001", 52.0903, 5.1205),
    ("De Oude Linde", "tree", "node/3001", 52.0911, 5.1222),
]


def by_name(places: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {place["name"]: place for place in places}


def expect(response: httpx.Response, status: int, row: str) -> Any:
    assert response.status_code == status, f"{row}: expected {status} ({TABLE}), got {response.text}"
    return response.json() if response.content else None


async def test_flow_a_play_area(anon_client, db):
    http = anon_client

    # 1. Log in: 204 and the session cookie
    expect(await http.get(PLAY_AREA), 401, "every route without a cookie")
    expect(await http.post(f"{API}/auth/login", json={"password": TEST_PASSWORD}), 204, "POST /auth/login")
    assert expect(await http.get(f"{API}/auth/me"), 200, "GET /auth/me") == {
        "authenticated": True,
        "auth_enabled": True,
        "role": "admin",
    }

    # 2. The play area exists, without a boundary and without places
    body = expect(await http.get(PLAY_AREA), 200, "GET /play-area")
    assert (body["name"], body["boundary"], body["places"]) == ("Speelveld", None, [])

    # 2a. Without a boundary nothing can be proposed or added yet
    no_boundary = expect(await http.post(f"{PLAY_AREA}/map/refresh"), 409, "map/refresh without boundary")
    assert no_boundary["detail"] == "Teken eerst je speelveld"
    expect(
        await http.post(f"{PLAY_AREA}/places", json={"name": "Te vroeg", **POINT_INSIDE}),
        409,
        "POST /places without boundary",
    )

    # 3. Save the boundary: the same coordinates come back and the center is the centroid
    body = expect(await http.put(PLAY_AREA, json={"name": "Speelveld", "boundary": square()}), 200, "PUT")
    assert body["boundary"] == square()
    assert body["center_lat"] == pytest.approx(SQUARE_CENTER["lat"])
    assert body["center_lon"] == pytest.approx(SQUARE_CENTER["lon"])

    # 4-5. The OSM places of a proposal (seeded; map/refresh is covered by test_flow_map.py)
    for name, kind, osm_id, lat, lon in OSM_PLACES:
        db.add(
            Place(
                play_area_id=body["id"], name=name, kind=kind, source="osm", osm_id=osm_id, lat=lat, lon=lon
            )
        )
    await db.commit()
    body = expect(await http.get(PLAY_AREA), 200, "GET /play-area")
    assert sorted(p["name"] for p in body["places"]) == ["Bankje", "De Oude Linde", "Speeltuin De Wilg"]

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

    # 10. Sprint 2: deleting an OSM place dismisses it; it is gone from the list (a new proposal leaves it
    # alone, see test_playfield_engine.py)
    response = await http.delete(f"{PLAY_AREA}/places/{bench['id']}")
    assert response.status_code == 204, f"DELETE an OSM place: {response.text}"
    expect(await http.delete(f"{PLAY_AREA}/places/{bench['id']}"), 404, "DELETE an already dismissed place")
    body = expect(await http.get(PLAY_AREA), 200, "GET /play-area")
    assert "Rustbank" not in by_name(body["places"])

    # 10a. Sprint 2, step 1: address, base, radius and margin; then the big square again
    step1 = {
        "boundary": square(),
        "address": "Domplein 9, 3512JE Utrecht",
        "base_lat": POINT_INSIDE["lat"],
        "base_lon": POINT_INSIDE["lon"],
        "radius_m": 60,
        "warning_margin_m": 12,
    }
    body = expect(await http.put(PLAY_AREA, json=step1), 200, "PUT /play-area with circle and base")
    assert body["base"] == {**POINT_INSIDE, "found": False}
    assert (body["radius_m"], body["warning_radius_m"]) == (60, 48)
    expect(await http.put(PLAY_AREA, json={"warning_margin_m": 60}), 422, "PUT margin >= stored radius")

    # 10b. Move a target: inside is fine, outside is 422; an OSM target becomes user_edited
    linde = by_name(body["places"])["De Oude Linde"]
    moved = expect(
        await http.patch(f"{PLAY_AREA}/places/{linde['id']}", json={**SANDPIT, "enabled": True}),
        200,
        "PATCH /places/{id} move",
    )
    assert (moved["lat"], moved["user_edited"], moved["direction"]) == (SANDPIT["lat"], True, "NE")
    expect(
        await http.patch(f"{PLAY_AREA}/places/{linde['id']}", json={"lat": 52.1, "lon": 5.13}),
        422,
        "PATCH /places/{id} move outside",
    )

    # 10c. Sprint 2, step 2: a yard feature from the palette, changed and removed
    tree = expect(
        await http.post(
            f"{PLAY_AREA}/yard-features",
            json={"kind": "tree", "geometry": {"type": "Point", "coordinates": [5.121, 52.0905]}},
        ),
        201,
        "POST /yard-features",
    )
    assert tree["crown_radius_m"] == 2.5
    expect(
        await http.patch(f"{PLAY_AREA}/yard-features/{tree['id']}", json={"kind": "hedge"}), 422, "PATCH kind"
    )
    changed = expect(
        await http.patch(
            f"{PLAY_AREA}/yard-features/{tree['id']}", json={"label": "Eik", "crown_radius_m": 5}
        ),
        200,
        "PATCH /yard-features/{id}",
    )
    assert (changed["label"], changed["crown_radius_m"]) == ("Eik", 5)
    assert [f["label"] for f in expect(await http.get(PLAY_AREA), 200, "GET")["yard_features"]] == ["Eik"]
    response = await http.delete(f"{PLAY_AREA}/yard-features/{tree['id']}")
    assert response.status_code == 204, f"DELETE /yard-features/{{id}}: {response.text}"
    expect(await http.delete(f"{PLAY_AREA}/yard-features/{tree['id']}"), 404, "DELETE /yard-features again")

    # 11. Log out: the play area needs a cookie again
    expect(await http.post(f"{API}/auth/logout"), 204, "POST /auth/logout")
    logged_out = expect(await http.get(PLAY_AREA), 401, "every route without a cookie")
    assert logged_out["detail"] == "Log opnieuw in"
