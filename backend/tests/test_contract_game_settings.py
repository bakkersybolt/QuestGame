"""Contract of /api/v1/settings/game (owner: track C, sprint 6b).

Foundation: the stubs answer 501; the body is already validated per the error code table (a value out of range
or an unknown key: 422 with `loc` = ["body", "values", <key>]; a note over 200 characters: 422). Track C
replaces the 501 tests with the real answers."""

import pytest

BASE = "/api/v1/settings/game"
VALID = {"values": {"wifi_weak_dbm": -75}}


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", BASE, None),
        ("GET", f"{BASE}/versions", None),
        ("POST", f"{BASE}/preview", VALID),
        ("PUT", BASE, {**VALID, "note": "wifi-grens naar -75", "recalculate": "all"}),
        ("POST", f"{BASE}/versions/1/restore", None),
    ],
)
async def test_not_built_yet(client, method, path, body):
    assert (await client.request(method, path, json=body)).status_code == 501


@pytest.mark.parametrize(("method", "path"), [("POST", f"{BASE}/preview"), ("PUT", BASE)])
@pytest.mark.parametrize(
    ("key", "value"), [("wifi_weak_dbm", -101), ("outdoor_threshold", 2), ("unknown", 1)]
)
async def test_value_out_of_range_or_unknown_key(client, method, path, key, value):
    response = await client.request(method, path, json={"values": {key: value}})
    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "values", key]]


async def test_note_longer_than_200_characters(client):
    response = await client.put(BASE, json={**VALID, "note": "x" * 201})
    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", "note"]]
