"""Devices API and the processing of device messages (with a fake broker, see conftest.py)."""

import json

import aiomqtt
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import SESSION_COOKIE, make_session_token
from app.iot import contract
from app.iot.broker import Broker, BrokerUnavailable
from app.iot.handlers import handle_device_message
from app.iot.service import get_iot
from app.main import app
from app.models.device import Command, Device, Telemetry

API = "/api/v1/devices"


async def create(client, name="Kas links", **extra):
    response = await client.post(API, json={"name": name, **extra})
    assert response.status_code == 201, response.text
    return response.json()


def msg(**fields) -> bytes:
    return json.dumps({"v": contract.VERSION, **fields}).encode()


async def test_create_device_makes_a_broker_account(client, iot):
    device = await create(client)
    assert device["device_id"] == "kas-links"
    assert device["online"] is False
    creds = device["credentials"]
    assert creds["mqtt_username"] == "kas-links" and len(creds["mqtt_password"]) >= 24

    cleanup, create_cmds = iot.broker.dynsec_calls
    assert [c["command"] for c in cleanup] == ["deleteClient", "deleteRole"]
    client_cmd = create_cmds[-1]
    assert client_cmd == {
        "command": "createClient",
        "username": "kas-links",
        "clientid": "kas-links",
        "password": creds["mqtt_password"],
        "roles": [{"rolename": "device-kas-links"}],
    }
    topics = {c["topic"] for c in create_cmds if c["command"] == "addRoleACL"}
    assert "devices/kas-links/telemetry" in topics and "devices/kas-links/cmd" in topics
    assert not any("+" in t or "#" in t for t in topics), "een apparaat mag alleen zijn eigen topics"


async def test_device_ids_are_unique(client):
    await create(client, "Kas")
    assert (await create(client, "Kas"))["device_id"] == "kas-2"
    response = await client.post(API, json={"name": "Ander", "device_id": "kas"})
    assert response.status_code == 409


async def test_create_without_broker_is_503(client, iot):
    iot.broker.connected = False
    response = await client.post(API, json={"name": "Kas"})
    assert response.status_code == 503
    assert (await client.get(API)).json() == []


async def test_send_command_follows_the_contract(client, iot):
    await create(client, "Kas")
    response = await client.post(f"{API}/kas/commands", json={"name": "blink", "args": {"times": 2}})
    assert response.status_code == 202, response.text
    command = response.json()
    assert command["status"] == "sent" and command["args"] == {"times": 2}

    device_id, sent = iot.broker.commands[0]
    assert device_id == "kas"
    assert sent.model_dump() == {
        "v": contract.VERSION,
        "id": command["id"],
        "name": "blink",
        "args": {"times": 2},
    }


async def test_invalid_commands_are_refused(client, iot):
    await create(client, "Kas")
    assert (await client.post(f"{API}/kas/commands", json={"name": "dans"})).status_code == 422
    assert (
        await client.post(f"{API}/kas/commands", json={"name": "blink", "args": {"times": 99}})
    ).status_code == 422
    assert iot.broker.commands == []


async def test_messages_update_device_and_reach_the_hub(client, db, iot):
    await create(client, "Kas")
    async with iot.hub.subscribe() as events:
        await handle_device_message(db, iot.hub, "devices/kas/info", msg(firmware="0.1.0", board="esp32dev"))
        await handle_device_message(db, iot.hub, "devices/kas/status", msg(state="online"))
        await handle_device_message(
            db, iot.hub, "devices/kas/telemetry", msg(uptime_ms=5000, data={"heap": 182340, "rssi": -61})
        )
        await handle_device_message(db, iot.hub, "devices/kas/log", msg(level="info", msg="hallo"))
        received = [events.get_nowait() for _ in range(4)]

    assert [e["type"] for e in received] == ["info", "status", "telemetry", "log"]
    assert received[2]["data"] == {"heap": 182340, "rssi": -61}

    device = (await client.get(f"{API}/kas")).json()
    assert device["online"] is True and device["firmware"] == "0.1.0"
    assert device["last_seen_at"].endswith("Z"), "tijden gaan als UTC naar de browser"
    telemetry = (await client.get(f"{API}/kas/telemetry")).json()
    assert telemetry[0]["data"]["rssi"] == -61

    await handle_device_message(db, iot.hub, "devices/kas/status", msg(state="offline"))
    assert (await client.get(f"{API}/kas")).json()["online"] is False


async def test_ack_completes_the_command(client, db, iot):
    await create(client, "Kas")
    ok = (await client.post(f"{API}/kas/commands", json={"name": "blink"})).json()
    bad = (await client.post(f"{API}/kas/commands", json={"name": "blink"})).json()

    await handle_device_message(db, iot.hub, "devices/kas/ack", msg(id=ok["id"], ok=True))
    await handle_device_message(
        db, iot.hub, "devices/kas/ack", msg(id=bad["id"], ok=False, error="invalid_args")
    )

    commands = {c["id"]: c for c in (await client.get(f"{API}/kas/commands")).json()}
    assert commands[ok["id"]]["status"] == "acked"
    assert commands[bad["id"]]["status"] == "failed" and commands[bad["id"]]["error"] == "invalid_args"


async def test_wrong_version_unknown_device_and_bad_json_are_ignored(client, db, iot):
    await create(client, "Kas")
    old = json.dumps({"v": contract.VERSION + 1, "uptime_ms": 1, "data": {}}).encode()
    for topic, payload in [
        ("devices/kas/telemetry", old),
        ("devices/kas/telemetry", b"{kapot"),
        ("devices/onbekend/telemetry", msg(uptime_ms=1, data={})),
        ("iets/anders", b"{}"),
    ]:
        await handle_device_message(db, iot.hub, topic, payload)
    assert (await client.get(f"{API}/kas/telemetry")).json() == []


async def test_delete_removes_device_data_and_account(client, db, iot):
    await create(client, "Kas")
    await handle_device_message(db, iot.hub, "devices/kas/telemetry", msg(uptime_ms=1, data={"t": 20}))
    await client.post(f"{API}/kas/commands", json={"name": "blink"})

    assert (await client.delete(f"{API}/kas")).status_code == 204
    assert iot.broker.dynsec_calls[-1][0] == {"command": "deleteClient", "username": "kas"}
    for model in (Device, Telemetry, Command):
        assert (await db.scalars(model.__table__.select())).all() == []


async def test_rotate_credentials(client, iot):
    first = (await create(client, "Kas"))["credentials"]["mqtt_password"]
    response = await client.post(f"{API}/kas/credentials")
    assert response.status_code == 200
    assert response.json()["mqtt_password"] != first
    assert iot.broker.dynsec_calls[-1][0]["command"] == "setClientPassword"


async def test_contract_endpoint_lists_the_commands(client):
    body = (await client.get("/api/v1/contract")).json()
    assert body["version"] == contract.VERSION
    times = body["commands"]["blink"]["properties"]["times"]
    assert (times["minimum"], times["maximum"], times["default"]) == (1, 20, 3)


def test_stream_says_hello(iot):
    app.dependency_overrides[get_iot] = lambda: iot
    try:
        # Without `with`: the lifespan (database, broker) does not run
        http = TestClient(app, cookies={SESSION_COOKIE: make_session_token(settings.APP_PASSWORD)})
        with http.websocket_connect(f"{API}/stream") as ws:
            assert ws.receive_json() == {"type": "hello", "broker_connected": True}
    finally:
        app.dependency_overrides.clear()


async def test_publish_on_a_closing_connection_is_broker_unavailable():
    """While the broker drops the backend (e.g. to apply its role), the API answers 503 instead of 500."""

    class ClosingClient:
        async def publish(self, *args, **kwargs):
            raise aiomqtt.MqttCodeError(4, "The client is not currently connected.")

    async def ignore(topic: str, payload: bytes) -> None:
        pass

    broker = Broker(settings, ignore)
    broker._client = ClosingClient()
    broker._connected.set()
    with pytest.raises(BrokerUnavailable):
        await broker.publish("devices/x/cmd", {"v": 1})
