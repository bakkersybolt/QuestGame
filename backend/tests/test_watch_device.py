"""tools/watch_device.py: lines, the mode and cmd payloads and --until, with a fake client (no broker)."""

import asyncio
import json
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import devtools  # noqa: E402 - lives in tools/, found through the path above
import watch_device  # noqa: E402 - lives in tools/, found through the path above

from app.iot import contract  # noqa: E402


@dataclass
class FakeTopic:
    value: str


@dataclass
class FakeMessage:
    topic: FakeTopic
    payload: bytes
    retain: bool = False


def msg(kind: str, retain: bool = False, device_id: str = "bord", **fields: object) -> FakeMessage:
    payload = json.dumps({"v": 1, **fields}).encode() if fields else b""
    return FakeMessage(FakeTopic(contract.topic(device_id, kind)), payload, retain)


class FakeClient:
    """Stands in for a connected aiomqtt.Client: replays `incoming`, records subscribe and publish.

    With `ack_ok` set it answers a published command with an ack for the same id, like a device.
    """

    def __init__(self, incoming: list[FakeMessage] | None = None, ack_ok: bool | None = None) -> None:
        self.incoming = list(incoming or [])
        self.ack_ok = ack_ok
        self.subscribed: list[str] = []
        self.published: list[tuple[str, str, int, bool]] = []

    async def subscribe(self, topic: str, qos: int = 0) -> None:
        self.subscribed.append(topic)

    async def publish(self, topic: str, payload: str, qos: int = 0, retain: bool = False) -> None:
        self.published.append((topic, payload, qos, retain))
        if self.ack_ok is not None and topic.endswith("/cmd"):
            command_id = json.loads(payload)["id"]
            error = {} if self.ack_ok else {"error": contract.ERROR_NOT_FOUND}
            self.incoming.append(msg(contract.KIND_ACK, id=command_id, ok=self.ack_ok, **error))

    @property
    def messages(self):
        async def replay():
            while self.incoming:
                yield self.incoming.pop(0)

        return replay()


# --- Lines ---------------------------------------------------------------------------------------------


def test_log_line_has_time_topic_level_component_and_text():
    raw = json.dumps({"v": 1, "level": "info", "msg": "🔊 Verbonden. Energie laag.", "component": "speaker"})
    line = watch_device.format_line("devices/bord/log", raw.encode(), now=0)
    stamp = line.split(" ")[0]
    assert len(stamp) == 8 and stamp.count(":") == 2
    assert line.endswith("devices/bord/log  [info] (speaker) 🔊 Verbonden. Energie laag.")


@pytest.mark.parametrize(
    ("kind", "fields", "core"),
    [
        ("status", {"state": "online"}, "online"),
        ("mode", {"mode": "low_energy"}, "mode=low_energy"),
        ("ack", {"id": "1234567890", "ok": True}, "id=12345678 ok"),
        ("ack", {"id": "abc", "ok": False, "error": "not_found"}, "id=abc fout: not_found"),
        (
            "info",
            {"firmware": "0.9.1", "board": "fb2", "reset_reason": "software"},
            "firmware=0.9.1 board=fb2",
        ),
        ("telemetry", {"uptime_ms": 5000, "data": {"temp_c": 21.5, "heap": 1}}, "uptime_ms=5000 temp_c=21.5"),
        ("cmd", {"id": "abcdefghij", "name": "blink", "args": {"times": 2}}, 'blink {"times":2} id=abcdefgh'),
        ("log", {"level": "warn", "msg": "zonder onderdeel"}, "[warn] zonder onderdeel"),
        ("compass", {"mode": "off"}, "compass=off"),
        ("compass", {"mode": "north"}, "compass=north"),
        (
            "compass",
            {"mode": "target", "lat_e6": 52090500, "lon_e6": 5121000, "radius_m": 10},
            "compass=target radius_m=10 lat_e6=52090500 lon_e6=5121000",
        ),
    ],
)
def test_core_of_each_kind(kind, fields, core):
    assert core in watch_device.summarize(kind, json.dumps({"v": 1, **fields}).encode())


def test_retained_empty_and_invalid_payloads():
    assert "(retained)" in watch_device.format_line(
        "devices/bord/status", b'{"state":"online"}', retained=True
    )
    assert "gewist" in watch_device.summarize("mode", b"")
    assert watch_device.summarize("log", b"geen json") == "(geen JSON) geen json"


# --- mode ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize("mode", contract.MODES)
def test_mode_payload_follows_the_contract(mode):
    assert json.loads(watch_device.mode_payload(mode)) == {"v": contract.VERSION, "mode": mode}


def test_unknown_mode_is_refused():
    with pytest.raises(ValueError, match="Onbekende mode"):
        watch_device.mode_payload("sleeping")


async def test_publish_mode_is_retained_on_the_mode_topic():
    client = FakeClient()
    assert await watch_device.publish_mode(client, "bord", "low_energy", out=lambda line: None) == 0
    assert client.published == [("devices/bord/mode", '{"v":1,"mode":"low_energy"}', 1, True)]


# --- compass -------------------------------------------------------------------------------------------


@pytest.mark.parametrize("mode", [contract.COMPASS_OFF, contract.COMPASS_NORTH])
def test_compass_payload_without_target(mode):
    assert json.loads(watch_device.compass_payload(mode)) == {"v": contract.VERSION, "mode": mode}


def test_compass_target_in_micro_degrees_follows_the_contract():
    payload = watch_device.compass_payload("target", lat=52.0905, lon=5.121, radius_m=10)
    assert json.loads(payload) == {
        "v": 1,
        "mode": "target",
        "lat_e6": 52_090_500,
        "lon_e6": 5_121_000,
        "radius_m": 10,
    }
    contract.Compass.model_validate_json(payload)


@pytest.mark.parametrize(
    ("mode", "fields", "error"),
    [
        ("quest", {}, "Onbekende kompasstand"),  # quest is a backend mode, the device only knows target
        ("target", {"lat": 52.0, "lon": 5.1}, "--radius"),
        ("target", {"lat": 52.0, "lon": 5.1, "radius_m": 31}, "radius_m"),
        ("target", {"lat": 91.0, "lon": 5.1, "radius_m": 10}, "lat_e6"),
        ("north", {"lat": 52.0, "lon": 5.1}, "alleen bij target"),
    ],
)
def test_invalid_compass_messages_are_refused(mode, fields, error):
    with pytest.raises(ValueError, match=error):
        watch_device.compass_payload(mode, **fields)


async def test_publish_compass_is_retained_qos1_on_the_compass_topic():
    client = FakeClient()
    payload = watch_device.compass_payload("north")
    assert await watch_device.publish_compass(client, "bord", payload, out=lambda line: None) == 0
    assert client.published == [("devices/bord/compass", '{"v":1,"mode":"north"}', 1, True)]


def test_compass_cli_arguments():
    args = watch_device.parse_args(
        ["compass", "bord", "target", "--lat", "52.09", "--lon", "5.12", "--radius", "15"]
    )
    assert (args.action, args.device_id, args.mode, args.lat, args.lon, args.radius) == (
        "compass",
        "bord",
        "target",
        52.09,
        5.12,
        15,
    )
    with pytest.raises(SystemExit):
        watch_device.parse_args(["compass", "bord", "quest"])


async def test_an_invalid_compass_message_exits_with_2_before_connecting(capsys):
    assert await watch_device.main(["compass", "bord", "target", "--lat", "52.0"]) == 2
    assert "Ongeldig kompasbericht" in capsys.readouterr().err


# --- cmd -----------------------------------------------------------------------------------------------


def test_command_gets_the_defaults_of_the_contract():
    command = watch_device.command_message("blink", {}, command_id="c1")
    assert command.model_dump() == {"v": 1, "id": "c1", "name": "blink", "args": {"times": 3}}
    phrase = watch_device.command_message("play_phrase", {"phrase": "connected_low_energy"})
    assert phrase.args == {"phrase": "connected_low_energy"} and phrase.id


@pytest.mark.parametrize(
    ("name", "args"),
    [("dance", {}), ("blink", {"times": 99}), ("play_phrase", {"phrase": "hallo"}), ("play_phrase", {})],
)
def test_invalid_commands_are_refused(name, args):
    with pytest.raises(ValueError):
        watch_device.command_message(name, args)


@pytest.mark.parametrize(("ack_ok", "code"), [(True, 0), (False, 1)])
async def test_cmd_publishes_on_cmd_and_waits_for_its_ack(ack_ok, code):
    client = FakeClient([msg("ack", id="other", ok=True)], ack_ok=ack_ok)  # an ack of another command first
    lines: list[str] = []
    command = watch_device.command_message("ping", {}, command_id="c42")

    assert await watch_device.send_command(client, "bord", command, wait_s=1, out=lines.append) == code
    ((topic, payload, qos, retain),) = client.published
    assert (topic, qos, retain) == ("devices/bord/cmd", contract.CMD_QOS, False)
    assert contract.Command.model_validate_json(payload).id == "c42"
    assert "devices/bord/ack" in client.subscribed
    assert "id=c42" in lines[-1]


async def test_cmd_without_ack_fails_after_the_timeout():
    lines: list[str] = []
    command = watch_device.command_message("ping", {})
    assert await watch_device.send_command(FakeClient(), "bord", command, wait_s=0.05, out=lines.append) == 1
    assert "Geen ack" in lines[-1]


# --- watch and --until ---------------------------------------------------------------------------------


async def test_watch_subscribes_to_the_kinds_and_prints_every_message():
    client = FakeClient([msg("status", retain=True, state="online"), msg("log", level="info", msg="hallo")])
    lines: list[str] = []
    assert await watch_device.watch(client, "bord", out=lines.append) == 0
    assert client.subscribed == [contract.topic("bord", kind) for kind in watch_device.WATCH_KINDS]
    assert len(lines) == 2 and lines[1].endswith("[info] hallo")


def test_watch_shows_the_compass():
    assert contract.KIND_COMPASS in watch_device.WATCH_KINDS


async def test_until_stops_at_the_first_matching_line():
    incoming = [
        msg("log", level="info", msg="eerst"),
        msg("mode", mode="low_energy"),
        msg("log", msg="later"),
    ]
    client = FakeClient(incoming)
    lines: list[str] = []
    assert await watch_device.watch(client, "bord", until="mode=low_energy", out=lines.append) == 0
    assert len(lines) == 2 and client.incoming  # the last message was not read


async def test_until_not_seen_gives_exit_code_1():
    client = FakeClient([msg("log", level="info", msg="iets anders")])
    lines: list[str] = []
    assert await watch_device.watch(client, "bord", until="🔊", out=lines.append) == 1
    assert "niet gezien" in lines[-1]


async def test_seconds_stop_a_quiet_watch():
    class Quiet(FakeClient):
        @property
        def messages(self):
            async def forever():
                await asyncio.sleep(60)
                yield None

            return forever()

    assert await watch_device.watch(Quiet(), "bord", seconds=0.05, out=lambda line: None) == 0
    assert await watch_device.watch(Quiet(), "bord", seconds=0.05, until="x", out=lambda line: None) == 1


# --- CLI and settings ----------------------------------------------------------------------------------


def test_watch_is_the_default_action():
    args = watch_device.parse_args(["firebeetle", "--seconds", "10", "--until", "🔊"])
    assert (args.action, args.device_id, args.seconds, args.until) == ("watch", "firebeetle", 10, "🔊")
    assert watch_device.parse_args(["mode", "bord", "connected"]).mode == "connected"
    with pytest.raises(SystemExit):
        watch_device.parse_args(["mode", "bord", "sleeping"])


def test_admin_account_comes_from_the_env_files(monkeypatch, tmp_path):
    (tmp_path / "backend").mkdir()
    (tmp_path / ".env").write_text("MQTT_PORT=1999\nMQTT_ADMIN_USER=root\nMQTT_ADMIN_PASSWORD=a\n")
    (tmp_path / "backend" / ".env").write_text("MQTT_ADMIN_PASSWORD=b\n")
    monkeypatch.setattr(devtools, "ROOT", tmp_path)
    for key in ("MQTT_HOST", "MQTT_PORT", "MQTT_TLS", "MQTT_ADMIN_USER", "MQTT_ADMIN_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    broker = devtools.mqtt_admin()
    assert (broker["port"], broker["username"], broker["password"], broker["host"]) == (
        "1999",
        "root",
        "b",
        "localhost",
    )
    monkeypatch.setenv("MQTT_ADMIN_PASSWORD", "c")
    assert devtools.mqtt_admin()["password"] == "c"


# --- Log chunks, ack and signal (sprint 6) ----------------------------------------------------------------


def test_watch_shows_log_chunks_and_their_acks():
    assert {contract.KIND_LOG_CHUNK, contract.KIND_LOG_CHUNK_ACK} <= set(watch_device.WATCH_KINDS)


def test_log_chunk_line_is_compact():
    chunk = {
        "session_id": "3f9a1c2e",
        "seq": 12,
        "boot_epoch": 1762500000,
        "start_ms": 0,
        "activity": "ssww" + "r" * 22 + "w" * 34,
        "steps": [0] * 60,
        "signals": [{"t": t} for t in range(0, 60, 10)],
    }
    core = watch_device.summarize("log_chunk", json.dumps({"v": 1, **chunk}).encode())
    assert core == "sessie=3f9a1c2e seq=12 60 s r=22 signalen=6"
    raw = json.dumps({"v": 1, **chunk, "boot_epoch": None, "activity": "ss", "steps": [0, 0], "signals": []})
    assert (
        watch_device.summarize("log_chunk", raw.encode())
        == "sessie=3f9a1c2e seq=12 2 s r=0 signalen=0 zonder tijd"
    )
    ack = json.dumps({"v": 1, "session_id": "3f9a1c2e", "seq": 12}).encode()
    assert watch_device.summarize("log_chunk_ack", ack) == "bevestigd sessie=3f9a1c2e seq=12"


def test_log_chunk_ack_payload_follows_the_contract():
    payload = watch_device.log_chunk_ack_payload("3f9a1c2e", 12)
    assert contract.LogChunkAck.model_validate_json(payload).seq == 12
    for session_id, seq in (("3F9A1C2E", 1), ("3f9a1c2e", -1)):
        with pytest.raises(ValueError):
            watch_device.log_chunk_ack_payload(session_id, seq)


async def test_ack_publishes_on_log_chunk_ack_qos1_not_retained():
    client = FakeClient()
    payload = watch_device.log_chunk_ack_payload("3f9a1c2e", 12)
    assert await watch_device.publish_log_chunk_ack(client, "bord", payload, out=lambda line: None) == 0
    assert client.published == [
        ("devices/bord/log_chunk_ack", '{"v":1,"session_id":"3f9a1c2e","seq":12}', 1, False)
    ]


def test_ack_and_signal_cli_arguments():
    args = watch_device.parse_args(["ack", "bord", "3f9a1c2e", "12"])
    assert (args.action, args.device_id, args.session_id, args.seq) == ("ack", "bord", "3f9a1c2e", 12)
    args = watch_device.parse_args(["signal", "bord", "--color", "ice"])
    assert (args.action, args.color, args.pattern) == ("signal", "ice", "contact")
    assert watch_device.parse_args(["signal", "bord"]).color == "wind"
    with pytest.raises(SystemExit):
        watch_device.parse_args(["signal", "bord", "--color", "lavender"])


async def test_an_invalid_ack_exits_with_2_before_connecting(capsys):
    assert await watch_device.main(["ack", "bord", "geen-hex", "1"]) == 2
    assert "Ongeldige bevestiging" in capsys.readouterr().err


@pytest.mark.parametrize(("ack_ok", "code"), [(True, 0), (False, 1)])
async def test_signal_is_a_command_with_pattern_and_color(ack_ok, code):
    command = watch_device.command_message("signal", {"pattern": "contact", "color": "wind"})
    assert command.args == {"pattern": "contact", "color": "wind"}
    client = FakeClient(ack_ok=ack_ok)
    assert await watch_device.send_command(client, "bord", command, out=lambda line: None) == code
    assert client.published[0][0] == "devices/bord/cmd"
