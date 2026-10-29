"""tools/simulate_device.py --clear-retained: empty retained status and info, with the own account."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import simulate_device  # noqa: E402 - lives in tools/, found through the path above


class FakeClient:
    """Stands in for aiomqtt.Client: records the connection and every publish."""

    instances: list["FakeClient"] = []

    def __init__(self, host: str, port: int, **kwargs: object) -> None:
        self.host, self.port, self.kwargs = host, port, kwargs
        self.published: list[tuple[str, bytes, int, bool]] = []
        FakeClient.instances.append(self)

    async def __aenter__(self) -> "FakeClient":
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    async def publish(self, topic: str, payload: bytes, qos: int = 0, retain: bool = False) -> None:
        self.published.append((topic, payload, qos, retain))


async def test_clear_retained_publishes_empty_retained_status_and_info(monkeypatch):
    FakeClient.instances.clear()
    monkeypatch.setattr(simulate_device.aiomqtt, "Client", FakeClient)
    creds = {"device_id": "sim-x", "mqtt_username": "sim-x", "mqtt_password": "pw"}

    await simulate_device.clear_retained("localhost", 1885, creds)

    (client,) = FakeClient.instances
    assert client.kwargs == {"username": "sim-x", "password": "pw", "identifier": "sim-x"}  # no last will
    assert client.published == [
        ("devices/sim-x/status", b"", 1, True),
        ("devices/sim-x/info", b"", 1, True),
    ]
