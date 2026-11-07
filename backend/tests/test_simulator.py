"""tools/simulate_device.py: --clear-retained (own account), the parts and the test commands."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import simulate_device  # noqa: E402 - lives in tools/, found through the path above

from app.iot import contract  # noqa: E402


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


async def test_clear_retained_publishes_empty_retained_status_info_and_components(monkeypatch):
    FakeClient.instances.clear()
    monkeypatch.setattr(simulate_device.aiomqtt, "Client", FakeClient)
    creds = {"device_id": "sim-x", "mqtt_username": "sim-x", "mqtt_password": "pw"}

    await simulate_device.clear_retained("localhost", 1885, creds)

    (client,) = FakeClient.instances
    assert client.kwargs == {"username": "sim-x", "password": "pw", "identifier": "sim-x"}  # no last will
    assert client.published == [
        ("devices/sim-x/status", b"", 1, True),
        ("devices/sim-x/info", b"", 1, True),
        ("devices/sim-x/components", b"", 1, True),
    ]


def test_simulated_components_are_valid_and_complete():
    message = contract.Components.model_validate_json(
        simulate_device.payload(components=simulate_device.COMPONENTS)
    )
    assert list(message.components) == list(contract.COMPONENT_IDS)
    assert {c.state for c in message.components.values()} <= set(contract.COMPONENT_STATES)


async def test_simulator_acks_the_test_commands():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    for name, args, ok in (
        ("test_led_ring", {"seconds": 5}, True),
        ("test_speaker", {}, True),
        ("test_speaker", {"seconds": 9}, False),
        ("test_gps", {"minutes": 30}, True),
        ("test_gps", {"minutes": 0}, True),
        ("test_gps", {"minutes": 61}, False),
    ):
        raw = json.dumps({"v": 1, "id": name + str(ok), "name": name, "args": args}).encode()
        await simulator.handle_command(client, raw)
        ack = json.loads(next(p for t, p, *_ in reversed(client.published) if t.endswith("/ack")))
        assert ack["ok"] is ok, name
        if not ok:
            assert ack["error"] == contract.ERROR_INVALID_ARGS


def test_simulated_diag_is_valid_and_has_no_position():
    for data in (simulate_device.gps_diag(5, 6), simulate_device.mic_diag(5)):
        contract.Diag.model_validate({"v": 1, "component": "gps", "uptime_ms": 1, "data": data})
    gps = simulate_device.gps_diag(5, 6)
    for sentence in gps["nmea"]:
        fields = sentence.split("*")[0].split(",")
        if fields[0].endswith("GGA"):
            assert fields[2:6] == ["", "", "", ""] and fields[9] == "", sentence
        if fields[0].endswith("RMC"):
            assert fields[3:9] == ["", "", "", "", "", ""], sentence


async def test_simulator_starts_and_stops_diag():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    for args, ok in (({"component": "gps", "seconds": 2}, True), ({"component": "imu"}, False)):
        raw = json.dumps({"v": 1, "id": "d", "name": "diag", "args": args}).encode()
        await simulator.handle_command(client, raw)
        ack = json.loads(next(p for t, p, *_ in reversed(client.published) if t.endswith("/ack")))
        assert ack["ok"] is ok, args
    assert "gps" in simulator.diag

    args = {"component": "gps", "seconds": 0}
    stop = json.dumps({"v": 1, "id": "s", "name": "diag", "args": args}).encode()
    await simulator.handle_command(client, stop)
    assert simulator.diag == {}
    logs = [json.loads(p) for t, p, *_ in client.published if t.endswith("/log")]
    assert any(log.get("component") == "gps" and "gestopt" in log["msg"] for log in logs)


async def test_simulator_logs_every_valid_mode():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    await simulator.handle_mode(client, b'{"v":1,"mode":"low_energy"}')
    await simulator.handle_mode(client, b'{"v":1,"mode":"sleeping"}')
    await simulator.handle_mode(client, b"")  # a cleared retained topic
    logs = [json.loads(p)["msg"] for t, p, *_ in client.published if t == "devices/sim-x/log"]
    assert logs == ["mode=low_energy", "Ongeldige mode genegeerd"]
    assert simulator.mode == "low_energy"


async def test_simulator_answers_play_phrase_like_the_firmware():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    cases = (("connected_low_energy", contract.ERROR_NOT_FOUND), ("hallo", contract.ERROR_INVALID_ARGS))
    for phrase, error in cases:
        raw = json.dumps({"v": 1, "id": phrase, "name": "play_phrase", "args": {"phrase": phrase}}).encode()
        await simulator.handle_command(client, raw)
        ack = json.loads(next(p for t, p, *_ in reversed(client.published) if t.endswith("/ack")))
        assert (ack["ok"], ack["error"]) == (False, error)
