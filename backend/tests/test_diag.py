"""Diagnosis per part (topic and command `diag`): passed on to the hub, never stored, kept in the journal."""

import json

from app.iot import contract, dynsec
from app.iot.handlers import handle_device_message
from app.iot.journal import MessageJournal

API = "/api/v1/devices"
DIAG_TOPIC = contract.topic("kas", contract.KIND_DIAG)


class NoDatabase:
    """A session that fails the test on any use: diag must not query, add or commit."""

    def __getattr__(self, name: str):
        raise AssertionError(f"diag mag de database niet gebruiken (session.{name})")


def _diag(**data) -> bytes:
    return json.dumps({"v": 1, "component": "gps", "uptime_ms": 4000, "data": data}).encode()


async def test_diag_reaches_the_hub_without_database(iot):
    payload = _diag(sats_used=3, utc="12:00:01", nmea=["$GPGSA,A,1*00"])
    async with iot.hub.subscribe() as events:
        await handle_device_message(NoDatabase(), iot.hub, DIAG_TOPIC, payload)
        event = events.get_nowait()

    assert event["type"] == "diag" and event["component"] == "gps" and event["uptime_ms"] == 4000
    assert event["data"] == {"sats_used": 3, "utc": "12:00:01", "nmea": ["$GPGSA,A,1*00"]}


async def test_invalid_diag_is_ignored_but_kept_in_the_journal(iot):
    nested = json.dumps({"v": 1, "component": "gps", "uptime_ms": 1, "data": {"pos": {"lat": 52.1}}}).encode()
    async with iot.hub.subscribe() as events:
        await handle_device_message(NoDatabase(), iot.hub, DIAG_TOPIC, nested)
        assert events.empty()

    entry = MessageJournal().record("in", DIAG_TOPIC, nested)
    assert not entry.valid and entry.error.startswith("data.pos")


async def test_log_passes_its_component(client, db, iot):
    assert (await client.post(API, json={"name": "Kas"})).status_code == 201
    payload = json.dumps({"v": 1, "level": "info", "msg": "Diagnose gestart", "component": "gps"}).encode()
    async with iot.hub.subscribe() as events:
        await handle_device_message(db, iot.hub, contract.topic("kas", contract.KIND_LOG), payload)
        event = events.get_nowait()
    assert event["component"] == "gps"


async def test_diag_command(client, iot):
    assert (await client.post(API, json={"name": "Kas"})).status_code == 201
    command = {"name": "diag", "args": {"component": "microphone"}}
    response = await client.post(f"{API}/kas/commands", json=command)
    assert response.status_code == 202, response.text
    assert response.json()["args"] == {"component": "microphone", "seconds": contract.DIAG_SECONDS_DEFAULT}
    assert iot.broker.commands[-1][1].name == "diag"

    for args in ({"component": "imu"}, {}, {"component": "gps", "seconds": 601}):
        bad = await client.post(f"{API}/kas/commands", json={"name": "diag", "args": args})
        assert bad.status_code == 422, args


def test_device_may_publish_diag():
    """A device gets publish rights on every kind in DEVICE_KINDS, so also on diag."""
    acls = json.dumps(dynsec.device_acls("kas"))
    assert contract.topic("kas", contract.KIND_DIAG) in acls
