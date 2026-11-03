"""Devices API and the processing of device messages (with a fake broker, see conftest.py)."""

import json
from datetime import datetime, timedelta

import aiomqtt
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import SESSION_COOKIE, make_session_token
from app.iot import contract, handlers
from app.iot.broker import Broker, BrokerUnavailable
from app.iot.handlers import handle_device_message
from app.iot.service import get_iot
from app.main import app
from app.models.device import Command, Device, Telemetry
from tests.factories import UNSET, components_payload, info_payload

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


# --- info with ip and reset_reason ----------------------------------------------------------------------


async def test_info_stores_ip_and_reset_reason(client, db, iot):
    await create(client, "Kas")
    async with iot.hub.subscribe() as events:
        await handle_device_message(
            db, iot.hub, "devices/kas/info", info_payload(reset_reason="ota_rollback")
        )
        event = events.get_nowait()

    assert {k: v for k, v in event.items() if k != "at"} == {
        "type": "info",
        "device_id": "kas",
        "firmware": "0.1.0",
        "board": "firebeetle2-esp32s3",
        "ip": "192.168.1.42",
        "reset_reason": "ota_rollback",
    }
    device = (await client.get(f"{API}/kas")).json()
    assert (device["ip"], device["reset_reason"]) == ("192.168.1.42", "ota_rollback")


async def test_info_without_ip_reflects_the_last_message(client, db, iot):
    """Older firmware sends no ip/reset_reason: the device shows the last info, not a stale address."""
    await create(client, "Kas")
    await handle_device_message(db, iot.hub, "devices/kas/info", info_payload())
    async with iot.hub.subscribe() as events:
        await handle_device_message(
            db, iot.hub, "devices/kas/info", info_payload(ip=UNSET, reset_reason=UNSET, firmware="0.0.9")
        )
        event = events.get_nowait()

    assert event["ip"] is None and event["reset_reason"] is None
    device = (await client.get(f"{API}/kas")).json()
    assert device["firmware"] == "0.0.9"
    assert device["ip"] is None and device["reset_reason"] is None


async def test_info_with_an_unknown_reset_reason_is_kept(client, db, iot):
    """Newer firmware may know a reason this backend does not: stored as is (the frontend says "Onbekend")."""
    await create(client, "Kas")
    await handle_device_message(db, iot.hub, "devices/kas/info", info_payload(reset_reason="cosmic_ray"))
    assert (await client.get(f"{API}/kas")).json()["reset_reason"] == "cosmic_ray"


# --- components ----------------------------------------------------------------------------------------


async def test_components_are_stored_and_passed_on(client, db, iot):
    await create(client, "Kas")
    assert (await client.get(f"{API}/kas")).json()["components"] is None
    async with iot.hub.subscribe() as events:
        await handle_device_message(db, iot.hub, "devices/kas/components", components_payload())
        event = events.get_nowait()

    assert event["type"] == "components" and event["device_id"] == "kas"
    assert event["components"]["speaker"] == {"state": "unchecked"}
    device = (await client.get(f"{API}/kas")).json()
    assert device["components"]["camera"] == {
        "state": "missing",
        "detail": "geen antwoord op 0x30 (flex-kabel?)",
    }
    assert device["components"]["speaker"] == {"state": "unchecked", "detail": None}
    assert device["components_at"] is not None


async def test_components_replace_the_previous_message(client, db, iot):
    """A part the device leaves out is gone: the last message is the whole picture."""
    await create(client, "Kas")
    await handle_device_message(db, iot.hub, "devices/kas/components", components_payload())
    await handle_device_message(
        db,
        iot.hub,
        "devices/kas/components",
        components_payload(imu={"state": "error", "detail": "meten mislukt"}),
    )
    components = (await client.get(f"{API}/kas")).json()["components"]
    assert components == {"imu": {"state": "error", "detail": "meten mislukt"}}


async def test_components_with_an_unknown_state_or_part_are_kept(client, db, iot):
    """Newer firmware may know more: passed on as is, the frontend shows it as unknown."""
    await create(client, "Kas")
    await handle_device_message(
        db, iot.hub, "devices/kas/components", components_payload(lidar={"state": "warming_up"})
    )
    assert (await client.get(f"{API}/kas")).json()["components"] == {
        "lidar": {"state": "warming_up", "detail": None}
    }


async def test_invalid_components_are_ignored(client, db, iot):
    await create(client, "Kas")
    await handle_device_message(
        db, iot.hub, "devices/kas/components", msg(components={"imu": {"detail": "x"}})
    )
    assert (await client.get(f"{API}/kas")).json()["components"] is None


@pytest.mark.parametrize(
    ("name", "args", "status"),
    [
        ("test_led_ring", {}, 202),
        ("test_led_ring", {"seconds": 10}, 202),
        ("test_led_ring", {"seconds": 11}, 422),
        ("test_speaker", {"seconds": 3}, 202),
        ("test_speaker", {"seconds": 4}, 422),
        ("test_speaker", {"seconds": 0}, 422),
        ("test_gps", {}, 202),
        ("test_gps", {"minutes": 0}, 202),
        ("test_gps", {"minutes": 60}, 202),
        ("test_gps", {"minutes": 61}, 422),
    ],
)
async def test_component_test_commands(client, iot, name, args, status):
    await create(client, "Kas")
    response = await client.post(f"{API}/kas/commands", json={"name": name, "args": args})
    assert response.status_code == status, response.text


async def test_sensor_unavailable_marks_the_command_failed(client, db, iot):
    await create(client, "Kas")
    command = (await client.post(f"{API}/kas/commands", json={"name": "test_speaker"})).json()
    await handle_device_message(
        db, iot.hub, "devices/kas/ack", msg(id=command["id"], ok=False, error="sensor_unavailable")
    )
    stored = (await client.get(f"{API}/kas/commands")).json()[0]
    assert (stored["status"], stored["error"]) == ("failed", "sensor_unavailable")


# --- ping, live and the error codes of the build plan (phase 1) -----------------------------------------


async def test_ping_ack_gives_latency_ms(client, db, iot, monkeypatch: pytest.MonkeyPatch):
    await create(client, "Kas")
    response = await client.post(f"{API}/kas/commands", json={"name": "ping"})
    assert response.status_code == 202, response.text
    ping = response.json()
    assert ping["args"] == {} and ping["latency_ms"] is None
    assert iot.broker.commands[0][1].name == "ping"

    sent_at = datetime.fromisoformat(ping["created_at"])
    monkeypatch.setattr(handlers, "utcnow", lambda: sent_at + timedelta(milliseconds=87))
    await handle_device_message(db, iot.hub, "devices/kas/ack", msg(id=ping["id"], ok=True))

    (command,) = (await client.get(f"{API}/kas/commands")).json()
    assert command["status"] == "acked"
    assert command["latency_ms"] == 87


async def test_failed_ack_also_has_latency_but_no_ack_has_none(client, db, iot):
    await create(client, "Kas")
    busy = (await client.post(f"{API}/kas/commands", json={"name": "live"})).json()
    waiting = (await client.post(f"{API}/kas/commands", json={"name": "ping"})).json()
    await handle_device_message(db, iot.hub, "devices/kas/ack", msg(id=busy["id"], ok=False, error="busy"))

    commands = {c["id"]: c for c in (await client.get(f"{API}/kas/commands")).json()}
    assert commands[busy["id"]]["status"] == "failed" and commands[busy["id"]]["error"] == "busy"
    assert commands[busy["id"]]["latency_ms"] >= 0
    assert commands[waiting["id"]]["latency_ms"] is None


async def test_live_command_gets_its_defaults(client, iot):
    await create(client, "Kas")
    response = await client.post(f"{API}/kas/commands", json={"name": "live"})
    assert response.status_code == 202, response.text
    assert response.json()["args"] == {"seconds": 60, "rate_hz": 5}

    stop = await client.post(f"{API}/kas/commands", json={"name": "live", "args": {"seconds": 0}})
    assert stop.status_code == 202 and stop.json()["args"] == {"seconds": 0, "rate_hz": 5}
    assert [c.args for _, c in iot.broker.commands] == [
        {"seconds": 60, "rate_hz": 5},
        {"seconds": 0, "rate_hz": 5},
    ]


@pytest.mark.parametrize(
    "args",
    [{"seconds": 301}, {"seconds": -1}, {"rate_hz": 0}, {"rate_hz": 11}, {"seconds": "lang"}],
)
async def test_live_out_of_bounds_is_422(client, iot, args):
    await create(client, "Kas")
    response = await client.post(f"{API}/kas/commands", json={"name": "live", "args": args})
    assert response.status_code == 422
    assert iot.broker.commands == []
    assert (await client.get(f"{API}/kas/commands")).json() == [], "een geweigerd commando wordt niet bewaard"


async def test_command_to_an_unknown_device_is_404(client, iot):
    response = await client.post(f"{API}/onbekend/commands", json={"name": "ping"})
    assert response.status_code == 404
    assert "onbekend" in response.json()["detail"]
    assert iot.broker.commands == []


async def test_command_without_broker_is_503_and_marked_failed(client, iot):
    await create(client, "Kas")
    iot.broker.connected = False
    response = await client.post(f"{API}/kas/commands", json={"name": "live", "args": {"seconds": 30}})
    assert response.status_code == 503
    assert "broker" in response.json()["detail"].lower()
    (command,) = (await client.get(f"{API}/kas/commands")).json()
    assert command["status"] == "failed" and command["error"] == "broker_unavailable"
    assert command["latency_ms"] is None
