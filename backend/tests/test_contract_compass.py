"""Contract of PUT /devices/{id}/compass and POST/DELETE /player/test-quest (owner: track A).

Foundation (sprint 5b): the stubs answer 501 for the admin; GET /devices/{id} already has `compass`.
Track A replaces the 501 tests with the rows of the error code table in the build plan.
"""

import pytest

from tests.factories import make_device, make_linked_player_with_place

STUBS = [
    ("PUT", "/api/v1/devices/comm-1/compass", {"mode": "north"}),
    ("POST", "/api/v1/player/test-quest", {"place_id": 1, "radius_m": 10}),
    ("DELETE", "/api/v1/player/test-quest", None),
]
IDS = ["PUT compass", "POST test-quest", "DELETE test-quest"]


@pytest.mark.parametrize(("method", "path", "body"), STUBS, ids=IDS)
async def test_stub_is_not_built_yet(client, db, method, path, body):
    await make_linked_player_with_place(db)
    response = await client.request(method, path, json=body)
    assert response.status_code == 501, response.text


async def test_device_has_its_compass(client, db):
    await make_device(db)
    device = (await client.get("/api/v1/devices/comm-1")).json()
    assert device["compass"] == {"mode": "quest", "target": None}
    listed = (await client.get("/api/v1/devices")).json()
    assert listed[0]["compass"] == {"mode": "quest", "target": None}
