"""Contract of /api/v1/settings/game (owner: track C, sprint 6b): the answers and the error code table (a
value out of range or an unknown key: 422 with `loc` = ["body", "values", <key>]; a note over 200
characters: 422; restoring a version that does not exist: 404)."""

from unittest.mock import AsyncMock

import pytest

from app.services import sensor_minutes
from app.services.game_settings_defs import SETTING_DEFS

BASE = "/api/v1/settings/game"
VALID = {"values": {"wifi_weak_dbm": -75}}


@pytest.fixture(autouse=True)
def no_rescore(monkeypatch):
    # sensor_minutes.rescore is built by track A; mocked until the merge
    monkeypatch.setattr(sensor_minutes, "rescore", AsyncMock(return_value=0))


async def test_read_without_versions_gives_the_defaults(client):
    response = await client.get(BASE)
    assert response.status_code == 200
    body = response.json()
    assert body["version"] == 0 and body["note"] is None and body["created_at"] is None
    assert [s["key"] for s in body["settings"]] == [d.key for d in SETTING_DEFS]
    assert all(s["value"] == s["default"] for s in body["settings"])


async def test_save_list_and_restore(client):
    saved = await client.put(BASE, json={**VALID, "note": "wifi-grens naar -75", "recalculate": "all"})
    assert saved.status_code == 200
    assert saved.json() == {"version": 1, "recalculated": 0, "skipped_receiving": 0}

    versions = (await client.get(f"{BASE}/versions")).json()
    assert versions[0]["version"] == 1 and versions[0]["is_active"]
    assert versions[0]["changes"] == [{"key": "wifi_weak_dbm", "before": -80, "after": -75}]

    restored = await client.post(f"{BASE}/versions/1/restore")
    assert restored.status_code == 200 and restored.json()["version"] == 2
    assert (await client.get(BASE)).json()["version"] == 2


async def test_preview_without_outings(client):
    response = await client.post(f"{BASE}/preview", json={**VALID, "from": "2026-11-07T00:00:00Z"})
    assert response.status_code == 200
    assert response.json() == {"outings": [], "skipped_receiving": 0}


async def test_restore_unknown_version(client):
    response = await client.post(f"{BASE}/versions/9/restore")
    assert response.status_code == 404
    assert response.json()["detail"] == "Deze versie bestaat niet."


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
