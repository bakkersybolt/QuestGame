"""Watch a device on the broker: its logs and log chunks live, set its `mode` or `compass`, acknowledge a log
chunk, or send it a command (also `signal`), without the backend.

    backend/.venv/bin/python tools/watch_device.py firebeetle                    # watch (Ctrl+C stops)
    backend/.venv/bin/python tools/watch_device.py watch firebeetle --seconds 10 # stop after 10 s
    backend/.venv/bin/python tools/watch_device.py watch firebeetle --until "mode=low_energy" --seconds 30
    backend/.venv/bin/python tools/watch_device.py mode firebeetle low_energy
    backend/.venv/bin/python tools/watch_device.py compass firebeetle north
    backend/.venv/bin/python tools/watch_device.py compass firebeetle target \
        --lat 52.0905 --lon 5.121 --radius 10
    backend/.venv/bin/python tools/watch_device.py cmd firebeetle play_phrase \
        --args '{"phrase": "connected_low_energy"}'
    backend/.venv/bin/python tools/watch_device.py ack firebeetle 3f9a1c2e 12     # acknowledge one log chunk
    backend/.venv/bin/python tools/watch_device.py signal firebeetle --color wind  # flash the head 4x

Connects with the broker's admin account (MQTT_ADMIN_USER/MQTT_ADMIN_PASSWORD from the .env in the project
root or backend/.env, like the backend) under its own client id, so the backend stays connected.
`watch` prints one line per message (time, topic, the core of the payload) of log, status, info, ack, mode,
compass, log_chunk (session, seq, seconds, how many `r`) and log_chunk_ack (with --telemetry also
telemetry). With --until it stops at the first line that contains the text: exit code 0, or 1 when --seconds
ran out first. Agents: always give --seconds (`timeout` does not work in their shell).
`mode`, `compass`, `ack`, `signal` and `cmd` bypass the backend and its database: devices.mode and
devices.compass_mode keep their value (the backend publishes them again at its next start or change), the
command is not stored (the backend logs "Ack ... voor onbekend commando") and `ack` lets the device delete a
chunk the backend may never have stored. Use them to test the device, not to play.
"""

import argparse
import asyncio
import json
import ssl
import sys
import time
import uuid
from collections.abc import Callable
from typing import Any

import aiomqtt

from devtools import contract, mqtt_admin

SUBCOMMANDS = ("watch", "mode", "compass", "cmd", "ack", "signal")
WATCH_KINDS = (
    contract.KIND_LOG,
    contract.KIND_STATUS,
    contract.KIND_INFO,
    contract.KIND_ACK,
    contract.KIND_MODE,
    contract.KIND_COMPASS,
    contract.KIND_LOG_CHUNK,
    contract.KIND_LOG_CHUNK_ACK,
)
ACK_TIMEOUT_S = 10.0
MAX_RAW = 200  # characters of a payload that is not JSON

Output = Callable[[str], None]


def _print(line: str) -> None:
    print(line, flush=True)  # flush: an agent reads the output of a background process


# --- Formatting ---------------------------------------------------------------------------------------


def summarize(kind: str, payload: bytes) -> str:
    """The core of a payload in one line, e.g. `[info] (speaker) 🔊 Verbonden.` for a log."""
    if not payload:
        return "(leeg: retained bericht gewist)"
    try:
        data = json.loads(payload)
    except ValueError:
        text = payload.decode("utf-8", errors="replace")
        return f"(geen JSON) {text[:MAX_RAW]}"
    if not isinstance(data, dict):
        return json.dumps(data, ensure_ascii=False)[:MAX_RAW]
    if kind == contract.KIND_LOG:
        component = f"({data['component']}) " if data.get("component") else ""
        return f"[{data.get('level', '?')}] {component}{data.get('msg', '')}"
    if kind == contract.KIND_STATUS:
        return str(data.get("state", data))
    if kind == contract.KIND_MODE:
        return f"mode={data.get('mode')}"
    if kind == contract.KIND_COMPASS:
        if data.get("mode") != contract.COMPASS_TARGET:
            return f"compass={data.get('mode')}"
        target = f"lat_e6={data.get('lat_e6')} lon_e6={data.get('lon_e6')}"
        return f"compass=target radius_m={data.get('radius_m')} {target}"
    if kind == contract.KIND_ACK:
        result = "ok" if data.get("ok") else f"fout: {data.get('error')}"
        return f"id={str(data.get('id', ''))[:8]} {result}"
    if kind == contract.KIND_LOG_CHUNK:
        return summarize_log_chunk(data)
    if kind == contract.KIND_LOG_CHUNK_ACK:
        return f"bevestigd sessie={data.get('session_id')} seq={data.get('seq')}"
    if kind == contract.KIND_CMD:
        args = json.dumps(data.get("args", {}), ensure_ascii=False, separators=(",", ":"))
        return f"{data.get('name')} {args} id={str(data.get('id', ''))[:8]}"
    # info, telemetry and the rest: key=value, with the measurements of `data` inline
    fields = {key: value for key, value in data.items() if key not in ("v", "data")}
    if isinstance(data.get("data"), dict):
        fields |= data["data"]
    return " ".join(f"{key}={value}" for key, value in fields.items())


def summarize_log_chunk(data: dict[str, Any]) -> str:
    """A log chunk in one line: session, seq, seconds, how many seconds `r`, and whether it has clock time."""
    activity = data.get("activity")
    activity = activity if isinstance(activity, str) else ""
    clock = "" if data.get("boot_epoch") is not None else " zonder tijd"
    signals = data.get("signals")
    count = len(signals) if isinstance(signals, list) else 0
    return (
        f"sessie={data.get('session_id')} seq={data.get('seq')} {len(activity)} s "
        f"r={activity.count(contract.ACTIVITY_RUN)} signalen={count}{clock}"
    )


def format_line(topic: str, payload: bytes, retained: bool = False, now: float | None = None) -> str:
    stamp = time.strftime("%H:%M:%S", time.localtime(now))
    parsed = contract.parse_topic(topic)
    kind = parsed[1] if parsed else ""
    return f"{stamp} {topic}{' (retained)' if retained else ''}  {summarize(kind, payload)}"


def _payload(message: aiomqtt.Message) -> bytes:
    return bytes(message.payload) if isinstance(message.payload, bytes | bytearray) else b""


# --- Messages -----------------------------------------------------------------------------------------


def mode_payload(mode: str) -> str:
    """`{"v":1,"mode":...}` for the retained mode topic; ValueError for a mode that is not in the contract."""
    if mode not in contract.MODES:
        raise ValueError(f"Onbekende mode '{mode}' (kies uit: {', '.join(contract.MODES)})")
    return contract.Mode(v=contract.VERSION, mode=mode).model_dump_json()


def compass_payload(
    mode: str, lat: float | None = None, lon: float | None = None, radius_m: int | None = None
) -> str:
    """The retained compass message; `target` needs lat/lon in degrees (sent as micro-degrees) and a radius.

    ValueError (pydantic's ValidationError is one) for a mode outside the contract or fields that do not fit.
    """
    if mode not in contract.COMPASS_MODES:
        raise ValueError(f"Onbekende kompasstand '{mode}' (kies uit: {', '.join(contract.COMPASS_MODES)})")
    fields: dict[str, Any] = {"v": contract.VERSION, "mode": mode}
    if mode == contract.COMPASS_TARGET:
        if lat is None or lon is None or radius_m is None:
            raise ValueError("target heeft --lat, --lon en --radius nodig")
        fields |= {"lat_e6": round(lat * 1_000_000), "lon_e6": round(lon * 1_000_000), "radius_m": radius_m}
    elif lat is not None or lon is not None:
        raise ValueError("--lat en --lon horen alleen bij target")
    return contract.Compass.model_validate(fields).model_dump_json(exclude_none=True)


def log_chunk_ack_payload(session_id: str, seq: int) -> str:
    """`{"v":1,"session_id":...,"seq":...}` for log_chunk_ack; ValueError when it breaks the contract."""
    return contract.LogChunkAck(v=contract.VERSION, session_id=session_id, seq=seq).model_dump_json()


def command_message(name: str, args: dict[str, Any], command_id: str | None = None) -> contract.Command:
    """A command like the API sends it: arguments checked and completed with the defaults of the contract."""
    args_model = contract.COMMAND_ARGS.get(name)
    if args_model is None:
        raise ValueError(f"Onbekend commando '{name}' (kies uit: {', '.join(sorted(contract.COMMAND_ARGS))})")
    checked = args_model.model_validate(args).model_dump()  # pydantic's ValidationError is a ValueError
    return contract.Command(v=contract.VERSION, id=command_id or str(uuid.uuid4()), name=name, args=checked)


# --- Actions on a connected client --------------------------------------------------------------------


async def watch(
    client: aiomqtt.Client,
    device_id: str,
    kinds: tuple[str, ...] = WATCH_KINDS,
    seconds: float | None = None,
    until: str | None = None,
    out: Output = _print,
) -> int:
    """Prints every message until Ctrl+C or --seconds; with `until`: 0 at the first matching line, else 1."""
    for kind in kinds:
        await client.subscribe(contract.topic(device_id, kind), qos=1)
    try:
        async with asyncio.timeout(seconds):
            async for message in client.messages:
                line = format_line(message.topic.value, _payload(message), bool(message.retain))
                out(line)
                if until and until in line:
                    return 0
    except TimeoutError:
        pass
    if until:
        out(f"✗ '{until}' niet gezien")
        return 1
    return 0


async def publish_mode(client: aiomqtt.Client, device_id: str, mode: str, out: Output = _print) -> int:
    topic = contract.topic(device_id, contract.KIND_MODE)
    await client.publish(topic, mode_payload(mode), qos=contract.MODE_QOS, retain=contract.MODE_RETAIN)
    out(f"mode={mode} retained op {topic} (de database van de backend weet dit niet)")
    return 0


async def publish_compass(client: aiomqtt.Client, device_id: str, payload: str, out: Output = _print) -> int:
    topic = contract.topic(device_id, contract.KIND_COMPASS)
    await client.publish(topic, payload, qos=contract.COMPASS_QOS, retain=contract.COMPASS_RETAIN)
    out(f"{payload} retained op {topic} (de database van de backend weet dit niet)")
    return 0


async def publish_log_chunk_ack(
    client: aiomqtt.Client, device_id: str, payload: str, out: Output = _print
) -> int:
    topic = contract.topic(device_id, contract.KIND_LOG_CHUNK_ACK)
    await client.publish(topic, payload, qos=contract.LOG_CHUNK_ACK_QOS, retain=contract.LOG_CHUNK_ACK_RETAIN)
    out(f"{payload} op {topic} (de backend heeft dit stuk niet per se opgeslagen)")
    return 0


async def send_command(
    client: aiomqtt.Client,
    device_id: str,
    command: contract.Command,
    wait_s: float = ACK_TIMEOUT_S,
    out: Output = _print,
) -> int:
    """Sends the command and prints the logs until its ack: 0 for ok, 1 for an error or no ack in time."""
    ack_topic = contract.topic(device_id, contract.KIND_ACK)
    await client.subscribe(ack_topic, qos=1)
    await client.subscribe(contract.topic(device_id, contract.KIND_LOG), qos=1)
    cmd_topic = contract.topic(device_id, contract.KIND_CMD)
    await client.publish(cmd_topic, command.model_dump_json(), qos=contract.CMD_QOS)
    out(format_line(cmd_topic, command.model_dump_json().encode()))
    try:
        async with asyncio.timeout(wait_s):
            async for message in client.messages:
                raw = _payload(message)
                out(format_line(message.topic.value, raw, bool(message.retain)))
                if message.topic.value != ack_topic:
                    continue
                try:
                    ack = contract.Ack.model_validate_json(raw)
                except ValueError:
                    continue
                if ack.id == command.id:
                    return 0 if ack.ok else 1
    except TimeoutError:
        pass
    out(f"✗ Geen ack binnen {wait_s:g} s (staat het apparaat online?)")
    return 1


# --- CLI ----------------------------------------------------------------------------------------------


def connect(host: str, port: int) -> aiomqtt.Client:
    """A client with the admin account and its own id (the same id would push another client off)."""
    broker = mqtt_admin()
    tls = broker["tls"].lower() in ("1", "true", "yes")
    return aiomqtt.Client(
        host,
        port,
        username=broker["username"],
        password=broker["password"],
        identifier=f"watch-{uuid.uuid4().hex[:8]}",
        tls_context=ssl.create_default_context() if tls else None,
    )


def parse_args(argv: list[str]) -> argparse.Namespace:
    broker = mqtt_admin()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--host", default=broker["host"], help="adres van de broker (MQTT_HOST)")
    common.add_argument("--port", type=int, default=int(broker["port"]), help="poort (MQTT_PORT in .env)")

    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="action", required=True)

    p_watch = sub.add_parser("watch", parents=[common], help="berichten live tonen (standaard)")
    p_watch.add_argument("device_id")
    p_watch.add_argument("--telemetry", action="store_true", help="ook de telemetrie tonen")
    p_watch.add_argument("--seconds", type=float, help="stop na zoveel seconden")
    p_watch.add_argument("--until", help="stop bij de eerste regel met deze tekst (exitcode 0, anders 1)")

    p_mode = sub.add_parser(
        "mode", parents=[common], help="mode retained publiceren (omzeilt de database van de backend)"
    )
    p_mode.add_argument("device_id")
    p_mode.add_argument("mode", choices=contract.MODES)

    p_compass = sub.add_parser(
        "compass", parents=[common], help="kompas retained publiceren (omzeilt de database van de backend)"
    )
    p_compass.add_argument("device_id")
    p_compass.add_argument("mode", choices=contract.COMPASS_MODES)
    p_compass.add_argument("--lat", type=float, help="breedtegraad van het doel in graden (alleen target)")
    p_compass.add_argument("--lon", type=float, help="lengtegraad van het doel in graden (alleen target)")
    p_compass.add_argument("--radius", type=int, help="aankomststraal in meter, 5-30 (alleen target)")

    p_cmd = sub.add_parser(
        "cmd", parents=[common], help="commando sturen en op de ack wachten (omzeilt de backend)"
    )
    p_cmd.add_argument("device_id")
    p_cmd.add_argument("name", choices=sorted(contract.COMMAND_ARGS))
    p_cmd.add_argument("--args", default="{}", help="argumenten als JSON, bijv. '{\"times\": 2}'")
    p_cmd.add_argument("--timeout", type=float, default=ACK_TIMEOUT_S, help="seconden wachten op de ack")

    p_ack = sub.add_parser(
        "ack",
        parents=[common],
        help="een logstuk bevestigen (omzeilt de backend: het apparaat wist het stuk)",
    )
    p_ack.add_argument("device_id")
    p_ack.add_argument("session_id", help="8 hextekens, zoals watch hem toont")
    p_ack.add_argument("seq", type=int)

    p_signal = sub.add_parser(
        "signal", parents=[common], help="de kop laten flitsen (commando signal, omzeilt de backend)"
    )
    p_signal.add_argument("device_id")
    p_signal.add_argument(
        "--color", choices=contract.SIGNAL_COLORS, default="wind", help="kleur van een wachter"
    )
    p_signal.add_argument(
        "--pattern", choices=contract.SIGNAL_PATTERNS, default=contract.SIGNAL_PATTERN_CONTACT
    )
    p_signal.add_argument("--timeout", type=float, default=ACK_TIMEOUT_S, help="seconden wachten op de ack")

    # `watch` is the default: `watch_device.py firebeetle` = `watch_device.py watch firebeetle`
    if argv and argv[0] not in SUBCOMMANDS and not argv[0].startswith("-"):
        argv = ["watch", *argv]
    return parser.parse_args(argv)


async def main(argv: list[str]) -> int:
    args = parse_args(argv)
    command = None
    compass = None
    ack = None
    if args.action == "ack":
        try:
            ack = log_chunk_ack_payload(args.session_id, args.seq)
        except ValueError as error:
            print(f"✗ Ongeldige bevestiging: {error}", file=sys.stderr)
            return 2
    if args.action == "signal":
        command = command_message(contract.CMD_SIGNAL, {"pattern": args.pattern, "color": args.color})
    if args.action == "compass":
        try:
            compass = compass_payload(args.mode, args.lat, args.lon, args.radius)
        except ValueError as error:
            print(f"✗ Ongeldig kompasbericht: {error}", file=sys.stderr)
            return 2
    if args.action == "cmd":
        try:
            parsed = json.loads(args.args)
            if not isinstance(parsed, dict):
                raise ValueError("--args moet een JSON-object zijn")
            command = command_message(args.name, parsed)
        except ValueError as error:
            print(f"✗ Ongeldige argumenten voor {args.name}: {error}", file=sys.stderr)
            return 2
    try:
        async with connect(args.host, args.port) as client:
            if args.action == "mode":
                return await publish_mode(client, args.device_id, args.mode)
            if compass is not None:
                return await publish_compass(client, args.device_id, compass)
            if ack is not None:
                return await publish_log_chunk_ack(client, args.device_id, ack)
            if command is not None:
                return await send_command(client, args.device_id, command, args.timeout)
            kinds = WATCH_KINDS + ((contract.KIND_TELEMETRY,) if args.telemetry else ())
            _print(f"Meekijken met '{args.device_id}' op {args.host}:{args.port} (Ctrl+C stopt)")
            return await watch(client, args.device_id, kinds, args.seconds, args.until)
    except aiomqtt.MqttError as error:
        print(f"✗ Broker niet bereikbaar op {args.host}:{args.port} ({error})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main(sys.argv[1:])))
    except KeyboardInterrupt:
        print("\nGestopt.")
