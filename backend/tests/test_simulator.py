"""tools/simulate_device.py: --clear-retained, the parts, the commands (signal, duplicate ids) and the log."""

import asyncio
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import sim_scenarios  # noqa: E402 - lives in tools/, found through the path above
import simulate_device  # noqa: E402 - lives in tools/, found through the path above

from app.iot import contract  # noqa: E402
from tests.factories import load_log_chunks  # noqa: E402


class FakeClient:
    """Stands in for aiomqtt.Client: records the connection and every publish."""

    instances: list["FakeClient"] = []

    def __init__(self, host: str, port: int, **kwargs: object) -> None:
        self.host, self.port, self.kwargs = host, port, kwargs
        self.published: list[tuple[str, bytes, int, bool]] = []
        self.subscribed: list[tuple[str, int]] = []
        FakeClient.instances.append(self)

    async def __aenter__(self) -> "FakeClient":
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    async def publish(self, topic: str, payload: bytes, qos: int = 0, retain: bool = False) -> None:
        self.published.append((topic, payload, qos, retain))

    async def subscribe(self, topic: str, qos: int = 0) -> None:
        self.subscribed.append((topic, qos))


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


def components(client: "FakeClient") -> dict[str, dict[str, str]]:
    """The parts in the last `components` message the simulator published ({} when none)."""
    for topic, raw, *_ in reversed(client.published):
        if topic.endswith("/components"):
            return contract.Components.model_validate_json(raw).model_dump()["components"]
    return {}


@pytest.mark.parametrize(
    ("calibrated", "aligned", "detail"),
    [
        (False, False, "niet gekalibreerd"),
        (True, False, "gekalibreerd, niet uitgelijnd"),
        (True, True, "gekalibreerd en uitgelijnd"),
        (False, True, "uitgelijnd, niet gekalibreerd"),
    ],
)
def test_compass_detail_like_the_firmware(calibrated: bool, aligned: bool, detail: str):
    assert simulate_device.compass_detail(calibrated, aligned) == detail


def test_simulated_compass_diagnosis_is_upright_and_still():
    data = simulate_device.compass_diagnosis()
    assert set(data) <= set(contract.MEASUREMENTS)
    contract.Live.model_validate({"v": 1, "uptime_ms": 1, "data": data})
    assert 9.7 < data["acc_x"] < 9.9 and data["tilt_deg"] < 2
    field = (data["mag_x_ut"] ** 2 + data["mag_y_ut"] ** 2 + data["mag_z_ut"] ** 2) ** 0.5
    assert 45 < field < 55  # the field of the earth in the Netherlands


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
        raw = json.dumps({"v": 1, "id": "d-" + args["component"], "name": "diag", "args": args}).encode()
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


def logs(client: FakeClient) -> list[str]:
    return [json.loads(p)["msg"] for t, p, *_ in client.published if t == "devices/sim-x/log"]


async def test_simulator_speaks_only_when_the_mode_changes():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    assert simulator.mode == "unlinked"  # like the firmware without a stored mode
    await simulator.handle_mode(client, b'{"v":1,"mode":"unlinked"}')  # retained, same value
    await simulator.handle_mode(client, b'{"v":1,"mode":"low_energy"}')
    await simulator.handle_mode(client, b'{"v":1,"mode":"low_energy"}')  # again after a reconnect
    await simulator.handle_mode(client, b'{"v":1,"mode":"sleeping"}')
    await simulator.handle_mode(client, b"")  # a cleared retained topic
    await simulator.handle_mode(client, b'{"v":1,"mode":"unlinked"}')  # reset onboarding
    await simulator.handle_mode(client, b'{"v":1,"mode":"connected"}')  # no phrase yet
    assert logs(client) == [
        "mode=unlinked (ongewijzigd, geen stem)",
        "mode=low_energy (was unlinked)",
        "🔊 Verbonden. Energie laag.",
        "mode=low_energy (ongewijzigd, geen stem)",
        "Ongeldige mode genegeerd",
        "mode=unlinked (was low_energy)",
        "🔊 Niet verbonden. Log in.",
        "mode=connected (was unlinked)",
    ]
    assert simulator.mode == "connected"


async def test_simulator_speaks_once_at_the_start():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)

    async def no_commands(_client: object) -> None:
        return None

    simulator.command_loop = no_commands  # type: ignore[method-assign]  # run() returns right away
    await simulator.run(client)  # type: ignore[arg-type]  # FakeClient stands in for aiomqtt.Client
    await simulator.run(client)  # type: ignore[arg-type]  # a reconnect: no voice again
    assert [m for m in logs(client) if m.startswith("🔊")] == ["🔊 Niet verbonden. Log in."]


async def test_simulator_plays_phrases_like_the_firmware():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    del simulator.phrases["not_connected_log_in"]  # as if its WAV were not on the device
    cases = (
        ("a", "connected_low_energy", True, None),
        ("a", "connected_low_energy", True, None),  # the same command again: only the ack
        ("b", "not_connected_log_in", False, contract.ERROR_NOT_FOUND),
        ("c", "hallo", False, contract.ERROR_INVALID_ARGS),
    )
    for command_id, phrase, ok, error in cases:
        raw = json.dumps(
            {"v": 1, "id": command_id, "name": "play_phrase", "args": {"phrase": phrase}}
        ).encode()
        await simulator.handle_command(client, raw)
        ack = json.loads(next(p for t, p, *_ in reversed(client.published) if t.endswith("/ack")))
        assert (ack["ok"], ack.get("error")) == (ok, error), phrase
    spoken = [m for m in logs(client) if m.startswith("🔊") or "piep" in m]
    assert spoken == [
        "🔊 Verbonden. Energie laag.",
        "Stem: /phrases/not_connected_log_in.wav ontbreekt, piep",
    ]


# --- Compass (sprint 5b) ---

TARGET = b'{"v":1,"mode":"target","lat_e6":52090500,"lon_e6":5121000,"radius_m":10}'


async def test_simulator_subscribes_to_the_compass():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)

    async def no_commands(_client: object) -> None:
        return None

    simulator.command_loop = no_commands  # type: ignore[method-assign]  # run() returns right away
    await simulator.run(client)  # type: ignore[arg-type]  # FakeClient stands in for aiomqtt.Client
    assert ("devices/sim-x/compass", contract.COMPASS_QOS) in client.subscribed


async def test_simulator_logs_the_compass():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    assert simulator.compass_mode == "off"  # like the firmware without a stored compass
    await simulator.handle_compass(client, TARGET)
    await simulator.handle_compass(client, b'{"v":1,"mode":"north"}')
    await simulator.handle_compass(client, b'{"v":1,"mode":"target"}')  # target without its fields
    await simulator.handle_compass(client, b"")  # a cleared retained topic: keeps the last one
    await simulator.handle_compass(client, b'{"v":1,"mode":"off"}')
    assert logs(client) == [
        "kompas: doel 10 m straal",
        "kompas: noorden",
        "Ongeldig kompasbericht genegeerd",
        "kompas: uit",
    ]
    assert simulator.compass_mode == "off"


async def test_simulator_walks_to_the_target_in_steps_of_5_m():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    assert simulator.compass_measurements() == {}  # off: no target measurements
    await simulator.handle_compass(client, TARGET)
    distances = []
    for _ in range(15):
        data = simulator.compass_measurements()
        contract.Telemetry.model_validate({"v": 1, "uptime_ms": 1, "data": data})
        assert 0 <= data["target_bearing_deg"] < 360
        assert set(data) <= set(contract.MEASUREMENTS)
        distances.append(data["target_distance_m"])
    assert distances[:3] == [60, 55, 50]
    assert distances[-3:] == [0, 0, 0]
    await simulator.handle_compass(client, TARGET)  # a new target starts again
    assert simulator.compass_measurements()["target_distance_m"] == 60
    await simulator.handle_compass(client, b'{"v":1,"mode":"north"}')
    assert simulator.compass_measurements() == {}


async def test_simulator_calibrates_the_compass():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    for command_id, args, ok in (("a", {"seconds": 10}, True), ("b", {}, True), ("c", {"seconds": 5}, False)):
        raw = json.dumps({"v": 1, "id": command_id, "name": "calibrate_compass", "args": args}).encode()
        await simulator.handle_command(client, raw)
        ack = json.loads(next(p for t, p, *_ in reversed(client.published) if t.endswith("/ack")))
        assert ack["ok"] is ok, args
    assert simulator.calibration is not None  # the second one replaced the first
    simulator.calibration.cancel()
    assert logs(client)[:2] == [
        "Kalibratie gestart: 10 s rondjes en achtjes",
        "Kalibratie gestart: 20 s rondjes en achtjes",
    ]
    await simulator.calibration_loop(client, 0)  # the time is up
    assert logs(client)[-1].startswith("Kompas gekalibreerd: ")  # like the firmware
    assert simulator.calibration is None
    # Like the firmware: components again, with the new detail of the compass
    assert components(client)["compass"] == {"state": "ok", "detail": "gekalibreerd, niet uitgelijnd"}


async def test_simulator_aligns_the_ring():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)

    async def align(command_id: str, args: dict[str, object]) -> dict[str, object]:
        raw = json.dumps({"v": 1, "id": command_id, "name": "align_ring", "args": args}).encode()
        await simulator.handle_command(client, raw)
        return json.loads(next(p for t, p, *_ in reversed(client.published) if t.endswith("/ack")))

    # confirm or cancel without start: invalid_args, like the firmware; an unknown step too
    assert await align("a", {"step": "confirm"}) == {"v": 1, "id": "a", "ok": False, "error": "invalid_args"}
    assert (await align("b", {"step": "cancel"}))["error"] == "invalid_args"
    assert (await align("c", {"step": "stop"}))["error"] == "invalid_args"
    assert (await align("d", {"step": "start"}))["ok"] is True
    assert simulator.alignment is not None
    assert (await align("e", {"step": "cancel"}))["ok"] is True
    assert simulator.alignment is None and not simulator.aligned
    assert (await align("f", {"step": "start"}))["ok"] is True
    assert (await align("g", {"step": "confirm"}))["ok"] is True
    assert simulator.aligned and simulator.alignment is None
    assert components(client)["compass"]["detail"] == "uitgelijnd, niet gekalibreerd"
    compass_logs = [log for log in logs(client) if not log.startswith("Commando")]
    assert compass_logs == [
        "Uitlijnen gestart: houd de communicator rechtop en draai led 0 naar het noorden",
        "Uitlijnen geannuleerd",
        "Uitlijnen gestart: houd de communicator rechtop en draai led 0 naar het noorden",
        "Ring uitgelijnd",
    ]
    # Without confirm the time runs out
    assert (await align("h", {"step": "start"}))["ok"] is True
    simulator.stop_alignment()
    await simulator.alignment_timeout(client, 0)
    assert logs(client)[-1] == "Uitlijnen geannuleerd: na 0 s niet vastgelegd"
    assert (await align("i", {"step": "confirm"}))["error"] == "invalid_args"


# --- signal and duplicate command ids (sprint 6) ---


async def command(
    simulator: "simulate_device.Simulator", client: FakeClient, command_id: str, name: str, args
):
    raw = json.dumps({"v": 1, "id": command_id, "name": name, "args": args}).encode()
    await simulator.handle_command(client, raw)
    return json.loads(next(p for t, p, *_ in reversed(client.published) if t.endswith("/ack")))


async def test_simulator_answers_signal_like_the_firmware():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    ack = await command(simulator, client, "s1", "signal", {"pattern": "contact", "color": "wind"})
    assert ack == {"v": 1, "id": "s1", "ok": True}
    assert logs(client)[-1] == "Signaal contact: flitst 4× lavendel"
    for command_id, args in (
        ("s2", {"pattern": "contact", "color": "grass"}),
        ("s3", {"pattern": "party", "color": "wind"}),
        ("s4", {"color": "wind"}),
    ):
        ack = await command(simulator, client, command_id, "signal", args)
        assert (ack["ok"], ack["error"]) == (False, "invalid_args"), args
    assert sum("flitst" in log for log in logs(client)) == 1


async def test_every_signal_color_has_a_dutch_name():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    for color, name in (
        ("fire", "vuurrood"),
        ("wind", "lavendel"),
        ("ice", "ijsblauw"),
        ("water", "waterblauw"),
    ):
        await command(simulator, client, color, "signal", {"pattern": "contact", "color": color})
        assert logs(client)[-1] == f"Signaal contact: flitst 4× {name}"


async def test_a_repeated_command_id_only_gets_its_first_ack_again():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    first = await command(simulator, client, "c1", "blink", {"times": 2})
    again = await command(simulator, client, "c1", "blink", {"times": 2})
    assert first == again == {"v": 1, "id": "c1", "ok": True}
    assert sum(log.startswith("Commando blink") for log in logs(client)) == 1  # not run again
    assert logs(client)[-1] == "Commando c1 al uitgevoerd: alleen de ack opnieuw"
    # A refused command keeps its refusal
    refused = await command(simulator, client, "c2", "signal", {"pattern": "contact", "color": "grass"})
    assert (
        await command(simulator, client, "c2", "signal", {"pattern": "contact", "color": "wind"}) == refused
    )
    assert not any("flitst" in log for log in logs(client))


async def test_the_simulator_remembers_the_last_8_command_ids():
    client = FakeClient("localhost", 1885)
    simulator = simulate_device.Simulator("sim-x", 1.0)
    await command(simulator, client, "first", "blink", {"times": 1})
    for number in range(8):
        await command(simulator, client, f"other-{number}", "ping", {})
    await command(simulator, client, "first", "blink", {"times": 1})  # forgotten: runs again
    assert sum(log.startswith("Commando blink") for log in logs(client)) == 2
    await command(simulator, client, "other-7", "ping", {})
    assert logs(client)[-1] == "Commando other-7 al uitgevoerd: alleen de ack opnieuw"


# --- The continuous log over a fake broker (sprint 6) ---


class FakeMessage:
    def __init__(self, topic: str, payload: bytes) -> None:
        self.topic = type("Topic", (), {"value": topic})()
        self.payload = payload


class FakeBroker(FakeClient):
    """A FakeClient with incoming messages: plays the backend by acknowledging every log chunk it gets.
    `acks(chunk, attempt)` says how many acks a chunk gets on its n-th publish (default: 1)."""

    def __init__(self, acks=None) -> None:
        super().__init__("localhost", 1885)
        self.incoming: asyncio.Queue[FakeMessage] = asyncio.Queue()
        self.acks = acks or (lambda chunk, attempt: 1)
        self.attempts: dict[tuple[str, int], int] = {}

    @property
    def messages(self):
        return self._messages()

    async def _messages(self):
        while True:
            yield await self.incoming.get()

    async def publish(self, topic: str, payload, qos: int = 0, retain: bool = False) -> None:
        raw = payload.encode() if isinstance(payload, str) else payload
        await super().publish(topic, raw, qos, retain)
        if topic == "devices/sim-x/log_chunk":
            chunk = json.loads(raw)
            chunk_key = (chunk["session_id"], chunk["seq"])
            self.attempts[chunk_key] = self.attempts.get(chunk_key, 0) + 1
            ack = json.dumps({"v": 1, "session_id": chunk["session_id"], "seq": chunk["seq"]}).encode()
            for _ in range(self.acks(chunk, self.attempts[chunk_key])):
                self.incoming.put_nowait(FakeMessage("devices/sim-x/log_chunk_ack", ack))

    def chunks(self) -> list[dict]:
        return [json.loads(p) for t, p, *_ in self.published if t == "devices/sim-x/log_chunk"]


def log_simulator(scenario: str, **kwargs) -> "simulate_device.Simulator":
    options = {"speed": 0, "resend_after": 0.05, "exit_when_done": True, "fixture_times": True, **kwargs}
    return simulate_device.Simulator("sim-x", 60.0, steps=sim_scenarios.steps(scenario), **options)


async def run(simulator: "simulate_device.Simulator", client: FakeClient) -> None:
    await asyncio.wait_for(simulator.run(client), timeout=10)  # type: ignore[arg-type]  # fake client


async def test_simulator_subscribes_to_log_chunk_ack():
    client = FakeBroker()
    simulator = simulate_device.Simulator("sim-x", 1.0)

    async def no_commands(_client: object) -> None:
        return None

    simulator.command_loop = no_commands  # type: ignore[method-assign]  # run() returns right away
    await run(simulator, client)
    assert ("devices/sim-x/log_chunk_ack", contract.LOG_CHUNK_ACK_QOS) in client.subscribed


async def test_a_scenario_publishes_the_chunks_of_its_fixture():
    client = FakeBroker()
    simulator = log_simulator("full")
    await run(simulator, client)
    assert simulator.stop_reason == "done"
    assert client.chunks() == load_log_chunks("afternoon")  # same chunks, same order, nothing twice
    raw = [p for t, p, qos, retain in client.published if t.endswith("/log_chunk")]
    assert raw[0] == json.dumps(load_log_chunks("afternoon")[0], separators=(",", ":")).encode()
    assert {(qos, retain) for t, _, qos, retain in client.published if t.endswith("/log_chunk")} == {
        (1, False)
    }
    assert "Log: alles bevestigd" in logs(client) and "Scenario klaar" in logs(client)
    assert len(simulator.store) == 0


async def test_a_lost_ack_makes_the_chunk_go_again():
    # The first publish of seq 3 gets no ack (lost); the resend does
    client = FakeBroker(acks=lambda chunk, attempt: 0 if chunk["seq"] == 3 and attempt == 1 else 1)
    simulator = log_simulator("partial")
    await run(simulator, client)
    seqs = [chunk["seq"] for chunk in client.chunks()]
    assert seqs.count(3) == 2 and all(seqs.count(n) == 1 for n in set(seqs) - {3})
    assert sorted(set(seqs)) == list(range(len(load_log_chunks("partial"))))
    assert seqs.index(3) < 4 < seqs.index(3, seqs.index(3) + 1)  # resent later, the window moved on
    assert any("Logstuk a1b2c3d4/3 (60 s" in log and "opnieuw verstuurd" in log for log in logs(client))
    assert simulator.sender.resent == 1 and len(simulator.store) == 0


async def test_a_duplicate_ack_is_ignored():
    client = FakeBroker(acks=lambda chunk, attempt: 2)
    simulator = log_simulator("go_to_place")
    await run(simulator, client)
    count = len(load_log_chunks("go_to_place"))
    assert len(client.chunks()) == count  # no extra sends
    duplicates = [log for log in logs(client) if log.startswith("Dubbele bevestiging van logstuk 9c0d1e2f/")]
    assert len(duplicates) == count
    assert simulator.stop_reason == "done" and len(simulator.store) == 0


async def test_never_more_than_4_chunks_unacknowledged():
    client = FakeBroker(acks=lambda chunk, attempt: 0)  # the backend is not there
    simulator = log_simulator("partial", resend_after=60.0, exit_when_done=False)
    task = asyncio.create_task(simulator.run(client))  # type: ignore[arg-type]  # fake client
    await asyncio.sleep(0.3)
    task.cancel()
    assert [chunk["seq"] for chunk in client.chunks()] == [0, 1, 2, 3]
    assert len(simulator.store) == len(load_log_chunks("partial"))


async def test_drop_after_keeps_the_rest_and_the_next_start_goes_on(tmp_path):
    path = tmp_path / "sim-x-log.json"
    afternoon = load_log_chunks("afternoon")
    # Only the first three chunks are acknowledged before the connection drops
    first = FakeBroker(acks=lambda chunk, attempt: 1 if chunk["seq"] < 3 else 0)
    dropped = log_simulator("full", store=sim_scenarios.ChunkStore.open(path), drop_after=5)
    await run(dropped, first)
    assert dropped.stop_reason == "drop"
    assert [chunk["seq"] for chunk in first.chunks()] == [0, 1, 2, 3, 4]
    stored = json.loads(path.read_text())["pending"]
    acked_first = {k for k in first.attempts if k[1] < 3} - {(c["session_id"], c["seq"]) for c in stored}
    # Nothing lost: every chunk is either acknowledged or in the file, in order
    assert sorted(acked_first | {(c["session_id"], c["seq"]) for c in stored}) == [
        ("3f9a1c2e", n) for n in range(len(afternoon))
    ]
    assert stored == [c for c in afternoon if ("3f9a1c2e", c["seq"]) not in acked_first]

    # The next start, without a scenario: sends what was kept and stops when all is acknowledged
    second = FakeBroker()
    store = sim_scenarios.ChunkStore.open(path)
    resumed = simulate_device.Simulator("sim-x", 60.0, store=store, resend_after=0.05, exit_when_done=True)
    await run(resumed, second)
    assert resumed.stop_reason == "done"
    assert second.chunks() == stored
    assert f"Log: {len(stored)} onbevestigde stukken gaan eerst" in logs(second)
    assert json.loads(path.read_text())["pending"] == []


async def test_drop_after_counts_published_chunks(tmp_path):
    client = FakeBroker(acks=lambda chunk, attempt: 0)
    simulator = log_simulator(
        "partial", store=sim_scenarios.ChunkStore.open(tmp_path / "log.json"), drop_after=3
    )
    await run(simulator, client)
    assert simulator.stop_reason == "drop" and simulator.chunks_published == 3
    assert [chunk["seq"] for chunk in client.chunks()] == [0, 1, 2]  # not the whole window
    assert len(sim_scenarios.ChunkStore.open(tmp_path / "log.json")) == len(load_log_chunks("partial"))


async def test_the_series_runs_its_steps_one_after_another():
    client = FakeBroker()
    simulator = log_simulator("first_contact_series", step_pause=0)
    await run(simulator, client)
    sessions = [chunk["session_id"] for chunk in client.chunks()]
    # Each step is its own session and starts only after the previous one is acknowledged
    order = list(dict.fromkeys(sessions))
    assert len(order) == 5
    assert sessions == sorted(sessions, key=order.index)
    assert client.chunks()[: len(load_log_chunks("partial"))] == load_log_chunks("partial")
    done = [log for log in logs(client) if log.startswith("Stap ")]
    assert done[0] == "Stap 1/5 'partial' klaar: alle stukken bevestigd"
    assert done[-1] == "Stap 5/5 'series_run_intervals' klaar: alle stukken bevestigd"


async def test_speed_paces_the_log_minutes():
    client = FakeBroker()
    simulator = log_simulator("partial", speed=60 * 50)  # one log minute in 20 ms
    loop = asyncio.get_running_loop()
    started = loop.time()
    await run(simulator, client)
    assert loop.time() - started >= len(load_log_chunks("partial")) * 0.02 * 0.9
    assert client.chunks() == load_log_chunks("partial")
