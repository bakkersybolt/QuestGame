"""The retained topic `mode`: publish_mode after a change, every mode again after each connect (sprint 5)."""

from app.iot import contract
from app.iot.service import publish_all_modes, publish_mode, sync_backend_role
from app.models.device import DeviceMode
from tests.factories import make_device, make_linked_player


async def test_publish_mode_is_retained_qos1(db, iot):
    device = await make_device(db, "comm-1")
    assert await publish_mode(iot.broker, device) is True
    assert iot.broker.published == [("devices/comm-1/mode", {"v": 1, "mode": "unlinked"}, 1, True)]
    contract.Mode.model_validate(iot.broker.published[0][1])


async def test_publish_mode_without_broker_returns_false(db, iot):
    device = await make_device(db, "comm-1")
    iot.broker.connected = False
    assert await publish_mode(iot.broker, device) is False
    assert iot.broker.published == []


async def test_new_device_is_unlinked(db):
    device = await make_device(db, "comm-1")
    assert device.mode == DeviceMode.UNLINKED
    assert (device.login_code, device.player_id) == (None, None)


async def test_every_mode_again_after_connect(db, iot):
    await make_device(db, "comm-2")
    await make_linked_player(db)  # comm-1, low_energy
    assert await publish_all_modes(db, iot.broker) == 2
    assert iot.broker.modes() == [("comm-1", "low_energy"), ("comm-2", "unlinked")]


async def test_every_mode_without_broker_stops_quietly(db, iot):
    await make_device(db, "comm-1")
    iot.broker.connected = False
    assert await publish_all_modes(db, iot.broker) == 0


async def test_backend_role_is_topped_up(iot):
    await sync_backend_role(iot.broker)
    (commands,) = iot.broker.dynsec_calls
    assert {c.get("topic") for c in commands} >= {"devices/+/cmd", "devices/+/mode"}
    iot.broker.connected = False
    await sync_backend_role(iot.broker)  # without broker: logged, no exception


async def test_device_read_has_the_onboarding_fields(client, db):
    await make_linked_player(db)
    device = (await client.get("/api/v1/devices/comm-1")).json()
    assert (device["login_code"], device["mode"]) == ("3751", "low_energy")
    assert device["player_id"] is not None


async def test_a_new_device_publishes_unlinked(client, iot):
    """Overwrites a retained mode of an earlier device with the same id."""
    response = await client.post("/api/v1/devices", json={"name": "Comm", "device_id": "comm-9"})
    assert response.status_code == 201
    assert ("devices/comm-9/mode", {"v": 1, "mode": "unlinked"}, 1, True) in iot.broker.published
