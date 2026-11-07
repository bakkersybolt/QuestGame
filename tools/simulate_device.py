"""A device without hardware: behaves like the firmware, so the app can be built and tested without an ESP32.

    backend/.venv/bin/python tools/simulate_device.py                 # device "simulator"
    backend/.venv/bin/python tools/simulate_device.py --device-id kas-2 --interval 2
    backend/.venv/bin/python tools/simulate_device.py --rollback      # as after a failed OTA update
    backend/.venv/bin/python tools/simulate_device.py --device-id kas-2 --clear-retained  # before removing it
    backend/.venv/bin/python tools/simulate_device.py --scenario partial --exit-when-done
    backend/.venv/bin/python tools/simulate_device.py --scenario first_contact_series --step 2
    backend/.venv/bin/python tools/simulate_device.py --scenario full --drop-after 5   # then start again

Creates the device through the API (or gives an existing one a new password), connects to the broker with
its own account and then sends status, info, telemetry and logs, and answers commands with an ack.
The head follows `mode` (start: unlinked); on a change, and once at the start, it logs "🔊 <text>" like the
voice of the firmware. `play_phrase` logs the text too (a phrase without WAV answers `not_found`).
Commands: `blink`, `ping` (only the ack), `live` (live measurements on `rate_hz` for `seconds`),
`test_led_ring`, `test_speaker` and `test_gps` (a log line; the state of the part does not change), `diag`
(a diag message per second about the GPS or the microphone, with NMEA sentences without position) and
`calibrate_compass` (ack at once, after `seconds` the log line "Kompas gekalibreerd: …" and `components`
again) and `align_ring` (start, confirm and cancel with the log lines of the firmware; confirm or cancel
without start: `invalid_args`; after 120 s without confirm the alignment is cancelled). The detail of the part
`compass` follows the calibration and the alignment like the firmware ("niet gekalibreerd", …,
"gekalibreerd en uitgelijnd").
Live also carries the diagnosis of the compass (mag_x/y/z_ut, acc_x/y/z, tilt_deg) of a communicator standing
upright and still (+x of the board up).
The compass follows the retained topic `compass` and logs it ("kompas: doel 10 m straal"); in `target` the
telemetry has a fake `target_distance_m` that shrinks 5 m per message down to 0, and a `target_bearing_deg`.
The parts (`components`) are those of the test set on 2026-11-03: everything works except the camera, and
there is no SD card; the keypad is turned off (KEYPAD_ENABLED=0).
`signal` acks at once and logs "Signaal contact: flitst 4× lavendel" (the color of the element). Like the
firmware it remembers the last 8 command ids: the same id again only gets its first ack, without running.
The continuous log (sprint 6, tools/sim_scenarios.py): `--scenario` plays an afternoon (times in the past,
`--speed` log minutes per real minute) as `log_chunk`s with a window of 4 and a resend after 30 s (shorter
with --speed); a chunk is only deleted after its `log_chunk_ack`. The unacknowledged chunks are kept in a
file (`--log-store`), so `--drop-after N` (stop after N chunks, like a lost connection) and a next start go on
without loss. `--exit-when-done` stops once every chunk is acknowledged ("Scenario klaar").
Keep it in step with the firmware: a new message or command works here first (skill device-koppeling).
"""

import argparse
import asyncio
import functools
import json
import random
import sys
import tempfile
import time
from collections import OrderedDict
from pathlib import Path

import aiomqtt

import sim_scenarios
from devtools import ApiError, api_url, contract, device_credentials, lan_ip, mqtt_port
from sim_scenarios import ChunkStore, LogSender, Step, chunk_text

FIRMWARE = "sim-0.1.0"
BOARD = "simulator"

# Like the firmware (firmware/src/sensors.cpp, audio.cpp, ...): the state per part, published retained
COMPONENTS: dict[str, dict[str, str]] = {
    "imu": {"state": "ok", "detail": "LSM6DS3TR-C"},
    "compass": {"state": "ok", "detail": "niet gekalibreerd"},  # Simulator.components(): follows the compass
    "climate": {"state": "ok", "detail": "SHT41"},
    "gps": {"state": "ok", "detail": "L76K"},
    "battery": {"state": "ok", "detail": "MAX17048"},
    "camera": {"state": "missing", "detail": "geen antwoord op 0x30 (flex-kabel?)"},
    "storage": {"state": "missing", "detail": "geen kaart (of breakout niet gevonden)"},
    "microphone": {"state": "ok", "detail": "SPM1423"},
    "speaker": {"state": "unchecked", "detail": "test met test_speaker"},
    "led_ring": {"state": "unchecked", "detail": "test met test_led_ring"},
    "keypad": {"state": "disabled", "detail": "uitgezet (KEYPAD_ENABLED=0)"},
    "button": {"state": "unchecked", "detail": "druk een keer op de knop"},
}
assert list(COMPONENTS) == list(contract.COMPONENT_IDS)

# Like firmware/src/head.h: the phrase spoken when the head changes to this mode (connected: none yet)
MODE_PHRASES: dict[str, str] = {
    contract.MODE_UNLINKED: contract.PHRASE_NOT_CONNECTED_LOG_IN,
    contract.MODE_LOW_ENERGY: contract.PHRASE_CONNECTED_LOW_ENERGY,
}


# Like the firmware: how the compass logs its mode (target adds the radius)
COMPASS_TEXTS = {
    contract.COMPASS_OFF: "uit",
    contract.COMPASS_NORTH: "noorden",
    contract.COMPASS_TARGET: "doel",
}
# The fake walk to a target: starts this far away and comes closer by TARGET_STEP_M per telemetry message
TARGET_START_M = 60
# align_ring start without confirm or cancel: cancelled after this (like ALIGN_TIMEOUT_MS in the firmware)
ALIGN_TIMEOUT_S = 120
TARGET_STEP_M = 5
TARGET_BEARING_DEG = 135.0

# signal: the head flashes this many times in the color of the element (Dutch names for the log line)
SIGNAL_FLASHES = 4
SIGNAL_COLOR_NAMES = {"fire": "vuurrood", "wind": "lavendel", "ice": "ijsblauw", "water": "waterblauw"}
assert set(SIGNAL_COLOR_NAMES) == set(contract.SIGNAL_COLORS)
# Like the firmware: the last ids it remembers; the same id again only gets its first ack
COMMAND_ID_MEMORY = 8
# How often the log sender looks for chunks to (re)send, at most
SEND_TICK_S = 0.2
# Wait between the steps of a scenario, so the backend can evaluate the outing and open the next quest
STEP_PAUSE_S = 3.0


def default_log_store(device_id: str) -> Path:
    """Where the unacknowledged chunks of a device stay between starts (the "flash" of the simulator)."""
    return Path(tempfile.gettempdir()) / f"questgame-sim-{device_id}-log.json"


def compass_detail(calibrated: bool, aligned: bool) -> str:
    """Like compass::detail() in the firmware: the detail of the part `compass`."""
    if calibrated:
        return "gekalibreerd en uitgelijnd" if aligned else "gekalibreerd, niet uitgelijnd"
    return "uitgelijnd, niet gekalibreerd" if aligned else "niet gekalibreerd"


def compass_diagnosis() -> dict[str, float]:
    """The diagnosis of the compass in the live stream: upright and still (+x of the board up), with noise."""
    return {
        "mag_x_ut": round(-45.1 + random.uniform(-0.4, 0.4), 2),
        "mag_y_ut": round(17.6 + random.uniform(-0.4, 0.4), 2),
        "mag_z_ut": round(-7.4 + random.uniform(-0.4, 0.4), 2),
        "acc_x": round(9.81 + random.uniform(-0.05, 0.05), 3),
        "acc_y": round(random.uniform(-0.05, 0.05), 3),
        "acc_z": round(random.uniform(-0.05, 0.05), 3),
        "tilt_deg": round(random.uniform(0.2, 1.5), 1),
    }


def compass_text(message: contract.Compass) -> str:
    """The log line of a compass message, e.g. "kompas: doel 10 m straal"."""
    text = f"kompas: {COMPASS_TEXTS[message.mode]}"
    return f"{text} {message.radius_m} m straal" if message.mode == contract.COMPASS_TARGET else text


def payload(**fields: object) -> str:
    return json.dumps({"v": contract.VERSION, **fields}, separators=(",", ":"))


def nmea(body: str) -> str:
    """A sentence with its checksum, like the firmware sends it after lib/nmea removed the position."""
    checksum = functools.reduce(lambda acc, char: acc ^ ord(char), body, 0)
    return f"${body}*{checksum:02X}"


def gps_diag(seconds: int, sats_used: int) -> dict[str, object]:
    """Like sensors::gpsDiag() in the firmware: never a position, also not in the NMEA sentences."""
    utc = time.strftime("%H%M%S", time.gmtime())
    in_view = [(5, 40, 83, 30), (13, 22, 301, 41), (15, 67, 190, 25), (18, 5, 40, 0), (24, 55, 250, 33)]
    gsv = ",".join(f"{sat:02d},{elev:02d},{az:03d},{snr or ''}" for sat, elev, az, snr in in_view[:4])
    fix = 1 if sats_used >= 4 else 0
    sentences = [
        nmea(f"GNGGA,{utc}.000,,,,,{fix},{sats_used:02d},1.2,,,,,,"),
        nmea(f"GNGSA,A,{3 if fix else 1},05,13,15,24,,,,,,,,,1.8,1.2,1.5,1"),
        nmea(f"GPGSV,2,1,{len(in_view):02d},{gsv}"),
        nmea(f"GNRMC,{utc}.000,{'A' if fix else 'V'},,,,,,,{time.strftime('%d%m%y', time.gmtime())},,,A"),
    ]
    return {
        "started": 1,
        "i2c_answers": 1,
        "module_id": 32,
        "sats_used": sats_used,
        "gnss_mode": 7,
        "utc": time.strftime("%H:%M:%S", time.gmtime()),
        "date": time.strftime("%Y-%m-%d", time.gmtime()),
        "reads": 40 + seconds * 6,
        "read_errors": 0,
        "nmea_cycles": seconds,
        "nmea_empty": 0,
        "nmea_bytes": sum(len(line) + 2 for line in sentences),
        "nmea_dropped": seconds,
        "sats_in_view": len(in_view),
        "max_snr": 41,
        "fix_quality": fix,
        "fix_mode": 3 if fix else 1,
        "hdop": 1.2,
        "nmea_utc": f"{utc[:2]}:{utc[2:4]}:{utc[4:]}",
        "test_running": 0,
        "nmea": sentences,
    }


def mic_diag(seconds: int) -> dict[str, object]:
    """Like audio::micDiag() in the firmware, for a microphone that works on the expected pins."""
    low, high = random.randint(-900, -300), random.randint(300, 900)
    return {
        "running": 1,
        "clk_pin": 47,
        "data_pin": 11,
        "channel": "L",
        "swapped": 0,
        "level_dbfs": round(random.uniform(-70, -45), 1),
        "mean": round(random.uniform(-40, 40), 1),
        "min": low,
        "max": high,
        "window_samples": 32000,
        "silent_windows": 0,
        "i2s_reads": 2000 + seconds * 130,
        "i2s_errors": 0,
        "i2s_bytes": 64000 * (seconds + 10),
        "probes": 1,
        "last_probe_s": 10 + seconds,
        "probe_1": "CLK 47 DATA 11: L~812 R=0, klok 3984, data 1873 wisselingen",
        "probe_1_l_range": 812,
        "probe_1_r_range": 0,
        "probe_1_clk_toggles": 3984,
        "probe_1_data_toggles": 1873,
        "probe_2": "nog niet gedaan",
    }


class Simulator:
    def __init__(
        self,
        device_id: str,
        interval: float,
        rollback: bool = False,
        *,
        store: ChunkStore | None = None,
        steps: tuple[Step, ...] = (),
        speed: float = sim_scenarios.DEFAULT_SPEED,
        resend_after: float | None = None,
        drop_after: int | None = None,
        step_pause: float = STEP_PAUSE_S,
        exit_when_done: bool = False,
        fixture_times: bool = False,
    ) -> None:
        self.device_id = device_id
        # The continuous log: the store is the "flash" (unacknowledged chunks), the sender the window
        self.store = store if store is not None else ChunkStore()
        resend = resend_after if resend_after is not None else sim_scenarios.resend_after_for(speed)
        self.sender = LogSender(self.store, resend_after=resend)
        self.scenario = steps
        self.speed = speed
        self.drop_after = drop_after
        self.chunks_published = 0  # first sends of this start (not the resends), for --drop-after
        self.step_pause = step_pause
        self.exit_when_done = exit_when_done
        self.fixture_times = fixture_times
        self.playback: asyncio.Task[None] | None = None
        # Chunks of the running step that are not "logged" yet (they enter the store at --speed)
        self.unlogged: list[sim_scenarios.Chunk] = []
        # "done" (scenario acknowledged, --exit-when-done) or "drop" (--drop-after); run() then returns
        self.stop_reason: str | None = None
        self.stopped = asyncio.Event()
        self.synced = asyncio.Event()  # set when the last unacknowledged chunk is acknowledged
        self.client: aiomqtt.Client | None = None
        # Command id -> its ack, the last COMMAND_ID_MEMORY (like the firmware)
        self.recent_commands: OrderedDict[str, str] = OrderedDict()
        self.interval = interval
        # Reason of the "previous start" in info: --rollback acts as after a failed OTA update
        self.reset_reason = "ota_rollback" if rollback else "power_on"
        self.started = time.monotonic()
        self.temperature = 20.0
        self.battery_pct = 87.0
        self.steps = 0
        self.live: asyncio.Task[None] | None = None
        self.diag: dict[str, asyncio.Task[None]] = {}
        # Like the firmware: the head starts in unlinked (nothing in NVS) and speaks once at power-on
        self.mode: str = contract.MODE_UNLINKED
        self.spoke_at_start = False
        # The WAVs "on LittleFS": every phrase of the contract (remove one to test not_found)
        self.phrases: dict[str, str] = dict(contract.PHRASES)
        # The compass (retained topic `compass`; the firmware keeps it in NVS): off until a message comes
        self.compass_mode: str = contract.COMPASS_OFF
        self.target_distance_m: int | None = None
        self.calibration: asyncio.Task[None] | None = None
        # align_ring: running between start and confirm/cancel (or the time-out)
        self.alignment: asyncio.Task[None] | None = None
        self.aligned = False
        self.calibrated = False

    def components(self) -> dict[str, dict[str, str]]:
        """The parts; the detail of `compass` follows the calibration and alignment (like the firmware)."""
        compass = {"state": "ok", "detail": compass_detail(self.calibrated, self.aligned)}
        return {**COMPONENTS, "compass": compass}

    async def publish_components(self, client: aiomqtt.Client) -> None:
        await client.publish(
            self.topic(contract.KIND_COMPONENTS), payload(components=self.components()), 1, retain=True
        )

    def topic(self, kind: str) -> str:
        return contract.topic(self.device_id, kind)

    def uptime_ms(self) -> int:
        return int((time.monotonic() - self.started) * 1000)

    async def speak(self, client: aiomqtt.Client, phrase: str) -> bool:
        """Like voice::play in the firmware: logs the text, or a beep for a missing WAV."""
        text = self.phrases.get(phrase)
        if text is None:
            await self.log(client, "warn", f"Stem: /phrases/{phrase}.wav ontbreekt, piep", "speaker")
            return False
        await self.log(client, "info", f"🔊 {text}", "speaker")
        return True

    async def log(self, client: aiomqtt.Client, level: str, msg: str, component: str | None = None) -> None:
        # flush: the e2e tests and agents read the output of a background process
        print(f"[{level}] {f'({component}) ' if component else ''}{msg}", flush=True)
        fields = {"level": level, "msg": msg, **({"component": component} if component else {})}
        await client.publish(self.topic(contract.KIND_LOG), payload(**fields))

    async def note(self, level: str, msg: str) -> None:
        """A log line without a client at hand: over MQTT while connected, otherwise only printed."""
        if self.client is not None:
            try:
                await self.log(self.client, level, msg)
                return
            except aiomqtt.MqttError:
                pass
        print(f"[{level}] {msg}", flush=True)

    def stop(self, reason: str) -> None:
        self.stop_reason = reason
        self.stopped.set()

    # --- The continuous log ---

    async def play(self) -> None:
        """Plays the steps of the scenario: each step's chunks enter the store one log minute at a time
        (--speed), then it waits until all are acknowledged and the step pause has passed."""
        total = len(self.scenario)
        for number, step in enumerate(self.scenario, start=1):
            chunks = step.chunks(fixture_times=self.fixture_times)
            self.unlogged = list(chunks)
            session = chunks[0]["session_id"]
            await self.note(
                "info",
                f"Scenario stap {number}/{total} '{step.name}': {len(chunks)} stukken (sessie {session})",
            )
            while self.unlogged:
                if self.speed > 0:
                    await asyncio.sleep(len(self.unlogged[0]["activity"]) / self.speed)
                self.store.add([self.unlogged.pop(0)])
            await self.wait_until_synced()
            await self.note("info", f"Stap {number}/{total} '{step.name}' klaar: alle stukken bevestigd")
            if number < total:
                await asyncio.sleep(self.step_pause)
        if self.scenario:
            await self.note("info", "Scenario klaar")
        if self.exit_when_done:
            await self.wait_until_synced()
            self.stop("done")

    async def wait_until_synced(self) -> None:
        while not self.sender.idle:
            self.synced.clear()
            await self.synced.wait()  # set by handle_log_chunk_ack when the store is empty

    def drop(self) -> None:
        """--drop-after: the connection is gone. The rest of the step is logged anyway (the communicator keeps
        logging offline) and stays in the store file for the next start; later steps are not played."""
        self.store.add(self.unlogged)
        self.unlogged = []
        if self.playback is not None:
            self.playback.cancel()
            self.playback = None
        self.stop("drop")

    async def send_loop(self, client: aiomqtt.Client) -> None:
        """Publishes what the window allows; after a (re)connect everything unacknowledged goes again."""
        self.sender.reconnected()
        tick = min(SEND_TICK_S, self.sender.resend_after / 5)
        while True:
            for chunk, again in self.sender.due():
                raw = json.dumps(chunk, separators=(",", ":"))
                qos = contract.DEVICE_KINDS[contract.KIND_LOG_CHUNK]
                await client.publish(self.topic(contract.KIND_LOG_CHUNK), raw, qos)
                if again:
                    await self.log(
                        client, "warn", f"Logstuk {chunk_text(chunk)} opnieuw verstuurd (geen bevestiging)"
                    )
                    continue
                self.chunks_published += 1
                print(f"→ logstuk {chunk_text(chunk)} verstuurd", flush=True)
                if self.drop_after is not None and self.chunks_published >= self.drop_after:
                    self.drop()
                    return
            await asyncio.sleep(tick)

    async def handle_log_chunk_ack(self, client: aiomqtt.Client, raw: bytes) -> None:
        """Like the firmware: delete the chunk after its ack; an ack for an unknown chunk is ignored."""
        try:
            ack = contract.LogChunkAck.model_validate_json(raw)
        except ValueError:
            await self.log(client, "warn", "Ongeldige bevestiging van een logstuk genegeerd")
            return
        name = f"{ack.session_id}/{ack.seq}"
        if not self.sender.ack((ack.session_id, ack.seq)):
            await self.log(client, "info", f"Dubbele bevestiging van logstuk {name} genegeerd")
            return
        print(f"✓ logstuk {name} bevestigd (nog {len(self.store)} onbevestigd)", flush=True)
        if self.sender.idle:
            self.synced.set()
            if not self.unlogged:
                await self.log(client, "info", "Log: alles bevestigd")

    async def run(self, client: aiomqtt.Client) -> None:
        await client.publish(
            self.topic(contract.KIND_STATUS), payload(state=contract.STATE_ONLINE), 1, retain=True
        )
        info = payload(firmware=FIRMWARE, board=BOARD, ip=lan_ip(), reset_reason=self.reset_reason)
        await client.publish(self.topic(contract.KIND_INFO), info, 1, retain=True)
        await self.publish_components(client)
        await client.subscribe(self.topic(contract.KIND_CMD), qos=contract.CMD_QOS)
        await client.subscribe(self.topic(contract.KIND_MODE), qos=contract.MODE_QOS)
        await client.subscribe(self.topic(contract.KIND_COMPASS), qos=contract.COMPASS_QOS)
        await client.subscribe(self.topic(contract.KIND_LOG_CHUNK_ACK), qos=contract.LOG_CHUNK_ACK_QOS)
        await self.log(client, "info", f"Simulator '{self.device_id}' verbonden")
        if not self.spoke_at_start:
            # The firmware speaks at power-on (also without wifi); the simulator at its first connection
            self.spoke_at_start = True
            phrase = MODE_PHRASES.get(self.mode)
            if phrase:
                await self.speak(client, phrase)
        self.client = client
        if self.store:
            await self.log(client, "info", f"Log: {len(self.store)} onbevestigde stukken gaan eerst")
        # The scenario lives across reconnects (the communicator keeps logging without a connection)
        if (self.scenario or self.exit_when_done) and self.playback is None and self.stop_reason is None:
            self.playback = asyncio.create_task(self.play(), name="scenario")
        telemetry = asyncio.create_task(self.telemetry_loop(client))
        sender = asyncio.create_task(self.send_loop(client), name="log-sender")
        commands = asyncio.create_task(self.command_loop(client), name="commands")
        stopped = asyncio.create_task(self.stopped.wait())
        try:
            # The command loop ends with MqttError when the connection drops; a stop (done, drop) ends it too
            done, _ = await asyncio.wait({commands, sender, stopped}, return_when=asyncio.FIRST_COMPLETED)
            for task in done & {commands, sender}:
                task.result()  # raises the MqttError of a dropped connection
        finally:
            self.client = None
            for task in (telemetry, sender, commands, stopped):
                task.cancel()
            self.stop_live()  # like the firmware: live stops when the connection is lost
            for task in self.diag.values():
                task.cancel()
            self.diag.clear()
            if self.calibration is not None:
                self.calibration.cancel()
                self.calibration = None
            self.stop_alignment()

    async def telemetry_loop(self, client: aiomqtt.Client) -> None:
        while True:
            self.temperature += random.uniform(-0.3, 0.3)
            self.battery_pct = max(5.0, self.battery_pct - 0.05)
            self.steps += random.randint(0, 12)
            data = {
                "heap": random.randint(170_000, 190_000),
                "rssi": -60,
                "psram_free": random.randint(8_250_000, 8_350_000),
                # The parts, with the same keys as the firmware (measurements in the contract)
                "temp_c": round(self.temperature, 2),
                "humidity": round(random.uniform(48, 56), 1),
                "battery_pct": round(self.battery_pct, 1),
                "battery_v": round(3.3 + self.battery_pct / 100 * 0.9, 3),
                "gps_sats": random.randint(0, 9),
                "steps": self.steps,
                "accel_g": round(random.uniform(0.97, 1.05), 3),
                "heading_deg": round(random.uniform(0, 360), 1),
                "mic_db": round(random.uniform(-70, -45), 1),
                "button_pressed": False,
                **self.compass_measurements(),
            }
            await client.publish(
                self.topic(contract.KIND_TELEMETRY), payload(uptime_ms=self.uptime_ms(), data=data)
            )
            await self.log(client, "debug", f"telemetrie verstuurd ({data['temp_c']} °C)")
            await asyncio.sleep(self.interval)

    def compass_measurements(self) -> dict[str, float | int]:
        """In `target`: the fake distance (5 m less each time, down to 0) and bearing; otherwise nothing."""
        if self.compass_mode != contract.COMPASS_TARGET or self.target_distance_m is None:
            return {}
        data: dict[str, float | int] = {
            "target_distance_m": self.target_distance_m,
            "target_bearing_deg": TARGET_BEARING_DEG,
        }
        self.target_distance_m = max(0, self.target_distance_m - TARGET_STEP_M)
        return data

    def stop_live(self) -> None:
        if self.live is not None:
            self.live.cancel()
            self.live = None

    def start_live(self, client: aiomqtt.Client, seconds: int, rate_hz: int) -> None:
        """A new live command replaces the running one; seconds 0 only stops."""
        self.stop_live()
        if seconds > 0:
            self.live = asyncio.create_task(self.live_loop(client, seconds, rate_hz), name="live")

    async def live_loop(self, client: aiomqtt.Client, seconds: int, rate_hz: int) -> None:
        period = 1 / rate_hz
        deadline = time.monotonic() + seconds
        sent = 0
        while time.monotonic() < deadline:
            data = {
                "heap": random.randint(245_000, 255_000),
                "psram_free": random.randint(8_250_000, 8_350_000),
                "rssi": random.randint(-64, -56),
                "chip_temp_c": round(random.uniform(39.0, 41.0), 1),
                "accel_g": round(random.uniform(0.95, 1.1), 3),
                "heading_deg": round(random.uniform(0, 360), 1),
                **compass_diagnosis(),
                "mic_db": round(random.uniform(-70, -45), 1),
                "button_pressed": 0,
            }
            await client.publish(
                self.topic(contract.KIND_LIVE), payload(uptime_ms=self.uptime_ms(), data=data), qos=0
            )
            sent += 1
            await asyncio.sleep(period)
        self.live = None
        await self.log(client, "info", f"Live gestopt na {seconds} s ({sent} metingen)")

    def start_diag(self, client: aiomqtt.Client, component: str, seconds: int) -> None:
        """A new diag command for a part replaces its running one; seconds 0 only stops."""
        running = self.diag.pop(component, None)
        if running is not None:
            running.cancel()
        if seconds > 0:
            task = asyncio.create_task(self.diag_loop(client, component, seconds), name="diag")
            self.diag[component] = task

    async def diag_loop(self, client: aiomqtt.Client, component: str, seconds: int) -> None:
        await self.log(client, "info", f"Diagnose gestart: {seconds} s", component)
        for second in range(seconds):
            data = gps_diag(second, min(9, second // 3)) if component == "gps" else mic_diag(second)
            message = payload(component=component, uptime_ms=self.uptime_ms(), data=data)
            await client.publish(self.topic(contract.KIND_DIAG), message, qos=0)
            await asyncio.sleep(1)
        self.diag.pop(component, None)
        text = f"Diagnose gestopt (tijd voorbij), {seconds} berichten verstuurd"
        await self.log(client, "info", text, component)

    async def command_loop(self, client: aiomqtt.Client) -> None:
        async for message in client.messages:
            raw = bytes(message.payload) if isinstance(message.payload, bytes | bytearray) else b""
            if message.topic.value == self.topic(contract.KIND_MODE):
                await self.handle_mode(client, raw)
            elif message.topic.value == self.topic(contract.KIND_COMPASS):
                await self.handle_compass(client, raw)
            elif message.topic.value == self.topic(contract.KIND_LOG_CHUNK_ACK):
                await self.handle_log_chunk_ack(client, raw)
            else:
                await self.handle_command(client, raw)

    async def handle_mode(self, client: aiomqtt.Client, raw: bytes) -> None:
        """Like the firmware: the voice speaks only when the mode changes (not for the same one again)."""
        if not raw:
            return  # an empty retained message clears the topic: nothing to do
        try:
            message = contract.Mode.model_validate_json(raw)
        except ValueError:
            await self.log(client, "warn", "Ongeldige mode genegeerd")
            return
        if message.mode == self.mode:
            await self.log(client, "info", f"mode={message.mode} (ongewijzigd, geen stem)")
            return
        before, self.mode = self.mode, message.mode
        await self.log(client, "info", f"mode={message.mode} (was {before})")
        phrase = MODE_PHRASES.get(message.mode)
        if phrase:
            await self.speak(client, phrase)

    async def handle_compass(self, client: aiomqtt.Client, raw: bytes) -> None:
        """Like the firmware: the ring follows the compass; a new target starts the fake walk again."""
        if not raw:
            return  # an empty retained message clears the topic: keep the last compass (like NVS)
        try:
            message = contract.Compass.model_validate_json(raw)
        except ValueError:
            await self.log(client, "warn", "Ongeldig kompasbericht genegeerd", "compass")
            return
        self.compass_mode = message.mode
        self.target_distance_m = TARGET_START_M if message.mode == contract.COMPASS_TARGET else None
        await self.log(client, "info", compass_text(message), "compass")

    async def calibration_loop(self, client: aiomqtt.Client, seconds: int) -> None:
        await asyncio.sleep(seconds)
        self.calibration = None
        self.calibrated = True
        text = "Kompas gekalibreerd: offset 0.0/0.0/0.0 uT, schaal 1.00/1.00/1.00 (simulator)"
        await self.log(client, "info", text, "compass")
        await self.publish_components(client)  # like the firmware: the app hears the outcome

    def start_calibration(self, client: aiomqtt.Client, seconds: int) -> None:
        """A new calibration replaces the running one."""
        if self.calibration is not None:
            self.calibration.cancel()
        self.calibration = asyncio.create_task(self.calibration_loop(client, seconds), name="calibrate")

    async def alignment_timeout(self, client: aiomqtt.Client, seconds: float) -> None:
        await asyncio.sleep(seconds)
        self.alignment = None
        await self.log(
            client, "warn", f"Uitlijnen geannuleerd: na {int(seconds)} s niet vastgelegd", "compass"
        )

    def stop_alignment(self) -> bool:
        """Ends a running alignment; False when none was running."""
        if self.alignment is None:
            return False
        self.alignment.cancel()
        self.alignment = None
        return True

    async def align_ring(self, client: aiomqtt.Client, step: str) -> str | None:
        """Like compass::startAlignment/confirmAlignment/cancelAlignment: the error code, or None."""
        if step == contract.ALIGN_RING_STEP_START:
            self.stop_alignment()  # a new start begins the time-out again
            self.alignment = asyncio.create_task(
                self.alignment_timeout(client, ALIGN_TIMEOUT_S), name="align-ring"
            )
            text = "Uitlijnen gestart: houd de communicator rechtop en draai led 0 naar het noorden"
            await self.log(client, "info", text, "compass")
            return None
        if not self.stop_alignment():
            return contract.ERROR_INVALID_ARGS
        if step == contract.ALIGN_RING_STEP_CONFIRM:
            self.aligned = True
            await self.log(client, "info", "Ring uitgelijnd", "compass")
            await self.publish_components(client)
        else:
            await self.log(client, "info", "Uitlijnen geannuleerd", "compass")
        return None

    async def handle_command(self, client: aiomqtt.Client, raw: bytes) -> None:
        try:
            command = contract.Command.model_validate_json(raw)
        except ValueError:
            await self.log(client, "warn", "Ongeldig commando ontvangen")
            return
        # Like the firmware: an id it remembers only gets its first ack again, without running
        known = self.recent_commands.get(command.id)
        if known is not None:
            self.recent_commands.move_to_end(command.id)
            await self.log(client, "info", f"Commando {command.id} al uitgevoerd: alleen de ack opnieuw")
            await client.publish(self.topic(contract.KIND_ACK), known, qos=1)
            return
        ok, error = True, None
        live_args: contract.LiveArgs | None = None
        diag_args: contract.DiagArgs | None = None
        calibrate_args: contract.CalibrateCompassArgs | None = None
        args_model = contract.COMMAND_ARGS.get(command.name)
        if args_model is None:
            ok, error = False, contract.ERROR_UNKNOWN_COMMAND
        else:
            try:
                args = args_model.model_validate(command.args)
            except ValueError:
                ok, error = False, contract.ERROR_INVALID_ARGS
            else:
                if command.name == contract.CMD_BLINK:
                    await self.log(client, "info", f"Commando blink: {args.times} keer knipperen")
                elif command.name == contract.CMD_LIVE:
                    live_args = args
                elif command.name == contract.CMD_TEST_LED_RING:
                    await self.log(client, "info", f"Led-ring test {args.seconds} s")
                elif command.name == contract.CMD_TEST_SPEAKER:
                    await self.log(client, "info", f"Testtoon {args.seconds} s")
                elif command.name == contract.CMD_TEST_GPS:
                    text = (
                        f"Satelliettest gestart: {args.minutes} min"
                        if args.minutes
                        else "Satelliettest gestopt"
                    )
                    await self.log(client, "info", text, "gps")
                elif command.name == contract.CMD_DIAG:
                    diag_args = args
                elif command.name == contract.CMD_CALIBRATE_COMPASS:
                    calibrate_args = args
                elif command.name == contract.CMD_ALIGN_RING:
                    error = await self.align_ring(client, args.step)
                    ok = error is None
                elif command.name == contract.CMD_PLAY_PHRASE:
                    if not await self.speak(client, args.phrase):
                        ok, error = False, contract.ERROR_NOT_FOUND
                elif command.name == contract.CMD_SIGNAL:
                    # Like the firmware: 4 flashes (200 ms on, 200 ms off), then back to what was there
                    color = SIGNAL_COLOR_NAMES[args.color]
                    text = f"Signaal {args.pattern}: flitst {SIGNAL_FLASHES}× {color}"
                    await self.log(client, "info", text, "led_ring")
        if not ok:
            await self.log(client, "warn", f"Commando '{command.name}' geweigerd: {error}")
        # The ack goes out at once (a ping is only this ack); live starts right after it
        ack = payload(id=command.id, ok=ok, **({"error": error} if error else {}))
        self.recent_commands[command.id] = ack
        while len(self.recent_commands) > COMMAND_ID_MEMORY:
            self.recent_commands.popitem(last=False)
        await client.publish(self.topic(contract.KIND_ACK), ack, qos=1)
        if live_args is not None:
            self.start_live(client, live_args.seconds, live_args.rate_hz)
            if live_args.seconds:
                text = f"Live gestart: {live_args.rate_hz} Hz, {live_args.seconds} s"
            else:
                text = "Live gestopt"
            await self.log(client, "info", text)
        if diag_args is not None:
            if diag_args.seconds == 0 and diag_args.component in self.diag:
                await self.log(client, "info", "Diagnose gestopt (stopcommando)", diag_args.component)
            self.start_diag(client, diag_args.component, diag_args.seconds)
        if calibrate_args is not None:
            # Like the firmware: the ack (started) is already out, the result comes as a log line
            text = f"Kalibratie gestart: {calibrate_args.seconds} s rondjes en achtjes"
            await self.log(client, "info", text, "compass")
            self.start_calibration(client, calibrate_args.seconds)


async def clear_retained(host: str, port: int, creds: dict[str, str]) -> None:
    """Removes the retained status, info and components of the device from the broker (empty retained)."""
    device_id = creds["device_id"]
    async with aiomqtt.Client(
        host, port, username=creds["mqtt_username"], password=creds["mqtt_password"], identifier=device_id
    ) as client:
        for kind in (contract.KIND_STATUS, contract.KIND_INFO, contract.KIND_COMPONENTS):
            await client.publish(contract.topic(device_id, kind), b"", qos=1, retain=True)
    print(f"Retained status, info en onderdelen van '{device_id}' verwijderd")


async def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--device-id", default="simulator", help="id van het apparaat (standaard: simulator)")
    parser.add_argument("--name", help="naam bij het aanmaken (standaard: de id)")
    parser.add_argument("--interval", type=float, default=5.0, help="seconden tussen metingen")
    parser.add_argument("--host", default="localhost", help="adres van de broker")
    parser.add_argument(
        "--port", type=int, default=mqtt_port(), help="poort van de broker (MQTT_PORT in .env)"
    )
    parser.add_argument("--api", default=api_url(), help="adres van de backend-API")
    parser.add_argument(
        "--rollback",
        action="store_true",
        help="meld reset_reason ota_rollback, alsof een update niet goed opstartte",
    )
    parser.add_argument(
        "--clear-retained",
        action="store_true",
        help="wis de retained status en info van het apparaat op de broker en stop (vóór verwijderen)",
    )
    log = parser.add_argument_group("continu log (sprint 6)")
    log.add_argument(
        "--scenario",
        choices=list(sim_scenarios.SCENARIOS),
        help="speel een middag na als logstukken (zie tools/sim_scenarios.py)",
    )
    log.add_argument("--step", type=int, help="alleen deze stap (1 = de eerste) van het scenario")
    log.add_argument(
        "--speed",
        type=float,
        default=sim_scenarios.DEFAULT_SPEED,
        help="logminuten per echte minuut (standaard 60: één stuk per seconde; 0 = alles meteen)",
    )
    log.add_argument(
        "--resend-after",
        type=float,
        help="seconden tot opnieuw versturen zonder bevestiging (standaard 30, gedeeld door --speed, min. 1)",
    )
    log.add_argument(
        "--drop-after", type=int, metavar="N", help="verbreek de verbinding na N verstuurde stukken en stop"
    )
    log.add_argument(
        "--step-pause", type=float, default=STEP_PAUSE_S, help="seconden tussen de stappen van een scenario"
    )
    log.add_argument("--exit-when-done", action="store_true", help="stop zodra alle stukken bevestigd zijn")
    log.add_argument(
        "--fixture-times",
        action="store_true",
        help="session_id en tijden precies als de fixture (anders nieuw, en het log eindigt nu)",
    )
    log.add_argument("--log-store", type=Path, help="bestand met de onbevestigde stukken")
    log.add_argument("--clear-log", action="store_true", help="gooi de bewaarde onbevestigde stukken weg")
    args = parser.parse_args()
    try:
        scenario = sim_scenarios.steps(args.scenario, args.step) if args.scenario else ()
    except ValueError as error:
        parser.error(str(error))
    if args.step is not None and not args.scenario:
        parser.error("--step hoort bij --scenario")
    if args.drop_after is not None and args.drop_after < 1:
        parser.error("--drop-after moet minstens 1 zijn")

    try:
        creds = device_credentials(args.api, args.name or args.device_id, args.device_id)
    except ApiError as error:
        print(f"✗ {error}", file=sys.stderr)
        return 1

    device_id = creds["device_id"]
    if args.clear_retained:
        try:
            await clear_retained(args.host, args.port, creds)
        except aiomqtt.MqttError as error:
            print(f"✗ Broker niet bereikbaar ({error})", file=sys.stderr)
            return 1
        return 0
    store_path = args.log_store or default_log_store(device_id)
    store = ChunkStore.open(store_path)
    if args.clear_log and store:
        print(f"{len(store)} bewaarde stukken weggegooid ({store_path})")
        store.clear()
    elif store:
        print(f"{len(store)} onbevestigde stukken uit {store_path}: die gaan eerst")
    simulator = Simulator(
        device_id,
        args.interval,
        rollback=args.rollback,
        store=store,
        steps=scenario,
        speed=args.speed,
        resend_after=args.resend_after,
        drop_after=args.drop_after,
        step_pause=args.step_pause,
        exit_when_done=args.exit_when_done,
        fixture_times=args.fixture_times,
    )
    will = aiomqtt.Will(
        contract.topic(device_id, contract.KIND_STATUS),
        payload(state=contract.STATE_OFFLINE),
        qos=1,
        retain=True,
    )
    print(f"Simulator '{device_id}' → mqtt://{args.host}:{args.port} (Ctrl+C stopt)")
    while True:
        try:
            async with aiomqtt.Client(
                args.host,
                args.port,
                username=creds["mqtt_username"],
                password=creds["mqtt_password"],
                identifier=device_id,
                will=will,
            ) as client:
                try:
                    await simulator.run(client)
                finally:
                    offline = payload(state=contract.STATE_OFFLINE)
                    await client.publish(
                        contract.topic(device_id, contract.KIND_STATUS), offline, 1, retain=True
                    )
        except aiomqtt.MqttError as error:
            print(f"Broker niet bereikbaar ({error}); opnieuw over 3 s", file=sys.stderr)
            await asyncio.sleep(3)
            continue
        if simulator.stop_reason == "drop":
            print(
                f"✂ Verbinding verbroken na {simulator.chunks_published} stukken (--drop-after); "
                f"{len(store)} onbevestigde stukken bewaard in {store_path}. "
                "Start de simulator opnieuw om verder te gaan.",
                flush=True,
            )
            return 0
        if simulator.stop_reason == "done":
            print("Scenario klaar: alle stukken bevestigd.", flush=True)
            return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\nSimulator gestopt.")
