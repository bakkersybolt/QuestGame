"""Test mode (app/testmode/, /api/v1/test-mode): the test communicator, its own outings and the endpoints.

The connection to the broker is not made here (`connect` is replaced); the simulator itself is tested in
test_simulator.py, the log processing in test_log_sync.py.
"""

import pytest
from sqlalchemy import select

from app.iot import contract
from app.main import app
from app.models.device import Device, DeviceMode
from app.models.outing import OutingStatus
from app.testmode import communicator as module
from app.testmode.communicator import DEVICE_ID, TestCommunicator, get_test_communicator, outing_step
from tests.test_log_sync import (  # noqa: F401 - open_meteo is autouse
    fake_evaluation,  # noqa: F401, F811 - fixture
    linked,
    open_meteo,  # noqa: F401 - autouse fixture: Open-Meteo never goes online
    outings_of,
    send_all,
)


@pytest.fixture
def communicator(monkeypatch: pytest.MonkeyPatch):
    """A fresh test communicator per test that never connects to a real broker."""
    fresh = TestCommunicator()
    monkeypatch.setattr(fresh, "connect", lambda: None)
    app.dependency_overrides[get_test_communicator] = lambda: fresh
    yield fresh
    app.dependency_overrides.pop(get_test_communicator, None)


# --- Self-made outings --------------------------------------------------------------------------------------


def test_outing_has_the_asked_minutes_and_runs():
    chunks = outing_step(6, 3, 22).chunks()
    # 2 indoor + 6 outdoor + the indoor minutes that close the outing
    assert len(chunks) == 2 + 6 + 5
    activity = "".join(chunk["activity"] for chunk in chunks)
    assert activity.count("r" * 22) == 3
    for chunk in chunks:
        contract.LogChunk.model_validate(chunk)
    assert len({chunk["session_id"] for chunk in chunks}) == 1


@pytest.mark.parametrize(("minutes", "runs", "seconds"), [(0, 0, 22), (2, 10, 20), (5, 1, 0), (5, 1, 500)])
def test_impossible_outing_is_refused(minutes, runs, seconds):
    with pytest.raises(ValueError):
        outing_step(minutes, runs, seconds)


async def test_outing_is_evaluated_by_the_backend(db, iot, fake_evaluation):  # noqa: F811
    """The chunks of a self-made outing go through the real log processing to one evaluated outing."""
    _, device = await linked(db)
    await send_all(db, iot, device, outing_step(4, 2, 22).chunks())
    [outing] = await outings_of(db)
    assert outing.status == OutingStatus.EVALUATED
    [measurement] = fake_evaluation.measurements()
    assert [run.duration_s for run in measurement.runs] == [22, 22]


# --- Endpoints ----------------------------------------------------------------------------------------------


async def test_status_before_anything(client, communicator):
    response = await client.get("/api/v1/test-mode")
    assert response.status_code == 200
    body = response.json()
    assert body["device_id"] == DEVICE_ID
    assert body["exists"] is False and body["prepared"] is False


async def test_prepare_makes_device_account_and_code(client, db, iot, communicator):
    response = await client.post("/api/v1/test-mode/device")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["exists"] and body["prepared"]
    assert len(body["login_code"]) == 4 and body["linked"] is False
    created = [c["command"] for call in iot.broker.dynsec_calls for c in call]
    assert "createClient" in created
    assert (DEVICE_ID, DeviceMode.UNLINKED) in iot.broker.modes()

    # A second time reuses the device, its code and its password (no new broker call)
    calls = len(iot.broker.dynsec_calls)
    again = await client.post("/api/v1/test-mode/device")
    assert again.json()["login_code"] == body["login_code"]
    assert len(iot.broker.dynsec_calls) == calls


async def test_link_links_the_player(client, db, iot, communicator):
    response = await client.post("/api/v1/test-mode/link")
    assert response.status_code == 200, response.text
    assert response.json()["linked"] is True
    device = await db.scalar(select(Device).where(Device.device_id == DEVICE_ID))
    await db.refresh(device)
    assert device.player_id is not None


async def test_outing_and_scenario_need_a_prepared_device(client, communicator):
    response = await client.post("/api/v1/test-mode/outing", json={"outdoor_minutes": 5})
    assert response.status_code == 409


async def test_outing_is_logged_and_a_second_waits(client, communicator):
    await client.post("/api/v1/test-mode/device")
    await client.put("/api/v1/test-mode/speed", json={"speed": 0})
    response = await client.post("/api/v1/test-mode/outing", json={"outdoor_minutes": 5, "runs": 1})
    assert response.status_code == 200, response.text
    assert response.json()["playing"] is True
    busy = await client.post("/api/v1/test-mode/scenario", json={"name": "partial"})
    assert busy.status_code == 409
    cleared = await client.delete("/api/v1/test-mode/log")
    assert cleared.json()["playing"] is False and cleared.json()["pending"] == 0


async def test_unknown_scenario_is_422(client, communicator):
    await client.post("/api/v1/test-mode/device")
    response = await client.post("/api/v1/test-mode/scenario", json={"name": "bestaat_niet"})
    assert response.status_code == 422


async def test_scenarios_are_listed(client, communicator):
    response = await client.get("/api/v1/test-mode/scenarios")
    names = [item["name"] for item in response.json()]
    assert "partial" in names and "first_contact_series" in names


async def test_player_may_not(player_client, communicator):
    response = await player_client.get("/api/v1/test-mode")
    assert response.status_code == 403


async def test_tools_missing_gives_503(client, communicator, monkeypatch, tmp_path):
    monkeypatch.setattr(module, "TOOLS_DIR", tmp_path)
    response = await client.post("/api/v1/test-mode/device")
    assert response.status_code == 503


def test_offline_message_follows_the_contract():
    """The last will and the goodbye on disconnect must pass the contract, or the game never sees offline."""
    simulate_device, _, _ = module._tools()
    message = contract.Status.model_validate_json(simulate_device.payload(state=contract.STATE_OFFLINE))
    assert message.state == contract.STATE_OFFLINE
