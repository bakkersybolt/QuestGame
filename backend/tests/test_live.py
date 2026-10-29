"""Live data (topic `live`): passed on to the WebSocket hub, never stored and without any database work."""

import asyncio
import json

from app.iot import contract
from app.iot.handlers import handle_device_message
from app.models.device import Telemetry
from tests.factories import live_payload

API = "/api/v1/devices"
LIVE_TOPIC = contract.topic("kas", contract.KIND_LIVE)
# Measurements are flat (number, text or bool), as in telemetry
NESTED_DATA = {"nested": {"niet": "toegestaan"}}


class NoDatabase:
    """A session that fails the test on any use: live must not query, add or commit."""

    def __getattr__(self, name: str):
        raise AssertionError(f"live mag de database niet gebruiken (session.{name})")


async def _create(client) -> None:
    response = await client.post(API, json={"name": "Kas"})
    assert response.status_code == 201, response.text


async def test_live_reaches_the_hub_with_its_data(iot):
    async with iot.hub.subscribe() as events:
        await handle_device_message(NoDatabase(), iot.hub, LIVE_TOPIC, live_payload())
        event = events.get_nowait()

    assert set(event) == {"type", "device_id", "at", "uptime_ms", "data"}
    assert event["type"] == "live" and event["device_id"] == "kas"
    assert event["uptime_ms"] == 12_000
    assert event["data"] == {"heap": 251_234, "psram_free": 8_123_456, "rssi": -61, "chip_temp_c": 40.5}
    assert event["at"].endswith("+00:00"), "de tijd van ontvangst in UTC"


async def test_live_is_not_stored(client, db, iot):
    await _create(client)
    before = (await client.get(f"{API}/kas")).json()
    for uptime in range(1000, 6000, 200):
        await handle_device_message(db, iot.hub, LIVE_TOPIC, live_payload(uptime_ms=uptime))

    assert (await db.scalars(Telemetry.__table__.select())).all() == []
    assert (await client.get(f"{API}/kas/telemetry")).json() == []
    # Not even last_seen_at: that would need a commit per live message
    assert (await client.get(f"{API}/kas")).json() == before


async def test_invalid_live_is_ignored(iot):
    old = json.dumps({"v": contract.VERSION + 1, "uptime_ms": 1, "data": {}}).encode()
    async with iot.hub.subscribe() as events:
        for payload in (old, b"{kapot", live_payload(uptime_ms=-1), live_payload(data=NESTED_DATA)):
            await handle_device_message(NoDatabase(), iot.hub, LIVE_TOPIC, payload)
        assert events.empty()


async def test_many_live_messages_do_not_block(iot):
    """10 Hz for a while: every message gets through, in order."""
    async with iot.hub.subscribe() as events:
        await asyncio.gather(
            *(
                handle_device_message(NoDatabase(), iot.hub, LIVE_TOPIC, live_payload(uptime_ms=i * 100))
                for i in range(50)
            )
        )
        received = [events.get_nowait()["uptime_ms"] for _ in range(50)]
    assert received == [i * 100 for i in range(50)]
