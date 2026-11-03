"""A device without hardware: behaves like the firmware, so the app can be built and tested without an ESP32.

    backend/.venv/bin/python tools/simulate_device.py                 # device "simulator"
    backend/.venv/bin/python tools/simulate_device.py --device-id kas-2 --interval 2
    backend/.venv/bin/python tools/simulate_device.py --rollback      # as after a failed OTA update
    backend/.venv/bin/python tools/simulate_device.py --device-id kas-2 --clear-retained  # before removing it

Creates the device through the API (or gives an existing one a new password), connects to the broker with
its own account and then sends status, info, telemetry and logs, and answers commands with an ack.
Commands: `blink`, `ping` (only the ack), `live` (live measurements on `rate_hz` for `seconds`),
`test_led_ring`, `test_speaker` and `test_gps` (a log line; the state of the part does not change).
The parts (`components`) are those of the test set on 2026-11-03: everything works except the camera, and
there is no SD card; the keypad is turned off (KEYPAD_ENABLED=0).
Keep it in step with the firmware: a new message or command works here first (skill device-koppeling).
"""

import argparse
import asyncio
import json
import random
import sys
import time

import aiomqtt

from devtools import ApiError, api_url, contract, device_credentials, lan_ip, mqtt_port

FIRMWARE = "sim-0.1.0"
BOARD = "simulator"

# Like the firmware (firmware/src/sensors.cpp, audio.cpp, ...): the state per part, published retained
COMPONENTS: dict[str, dict[str, str]] = {
    "imu": {"state": "ok", "detail": "LSM6DS3TR-C"},
    "compass": {"state": "ok", "detail": "LIS3MDL"},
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


def payload(**fields: object) -> str:
    return json.dumps({"v": contract.VERSION, **fields}, separators=(",", ":"))


class Simulator:
    def __init__(self, device_id: str, interval: float, rollback: bool = False) -> None:
        self.device_id = device_id
        self.interval = interval
        # Reason of the "previous start" in info: --rollback acts as after a failed OTA update
        self.reset_reason = "ota_rollback" if rollback else "power_on"
        self.started = time.monotonic()
        self.temperature = 20.0
        self.battery_pct = 87.0
        self.steps = 0
        self.live: asyncio.Task[None] | None = None

    def topic(self, kind: str) -> str:
        return contract.topic(self.device_id, kind)

    def uptime_ms(self) -> int:
        return int((time.monotonic() - self.started) * 1000)

    async def log(self, client: aiomqtt.Client, level: str, msg: str) -> None:
        print(f"[{level}] {msg}")
        await client.publish(self.topic(contract.KIND_LOG), payload(level=level, msg=msg))

    async def run(self, client: aiomqtt.Client) -> None:
        await client.publish(
            self.topic(contract.KIND_STATUS), payload(state=contract.STATE_ONLINE), 1, retain=True
        )
        info = payload(firmware=FIRMWARE, board=BOARD, ip=lan_ip(), reset_reason=self.reset_reason)
        await client.publish(self.topic(contract.KIND_INFO), info, 1, retain=True)
        await client.publish(
            self.topic(contract.KIND_COMPONENTS), payload(components=COMPONENTS), 1, retain=True
        )
        await client.subscribe(self.topic(contract.KIND_CMD), qos=contract.CMD_QOS)
        await self.log(client, "info", f"Simulator '{self.device_id}' verbonden")
        telemetry = asyncio.create_task(self.telemetry_loop(client))
        try:
            await self.command_loop(client)  # ends with MqttError when the connection drops
        finally:
            telemetry.cancel()
            self.stop_live()  # like the firmware: live stops when the connection is lost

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
            }
            await client.publish(
                self.topic(contract.KIND_TELEMETRY), payload(uptime_ms=self.uptime_ms(), data=data)
            )
            await self.log(client, "debug", f"telemetrie verstuurd ({data['temp_c']} °C)")
            await asyncio.sleep(self.interval)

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

    async def command_loop(self, client: aiomqtt.Client) -> None:
        async for message in client.messages:
            await self.handle_command(client, bytes(message.payload))

    async def handle_command(self, client: aiomqtt.Client, raw: bytes) -> None:
        try:
            command = contract.Command.model_validate_json(raw)
        except ValueError:
            await self.log(client, "warn", "Ongeldig commando ontvangen")
            return
        ok, error = True, None
        live_args: contract.LiveArgs | None = None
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
                    await self.log(client, "info", text)
        if not ok:
            await self.log(client, "warn", f"Commando '{command.name}' geweigerd: {error}")
        # The ack goes out at once (a ping is only this ack); live starts right after it
        ack = payload(id=command.id, ok=ok, **({"error": error} if error else {}))
        await client.publish(self.topic(contract.KIND_ACK), ack, qos=1)
        if live_args is not None:
            self.start_live(client, live_args.seconds, live_args.rate_hz)
            if live_args.seconds:
                text = f"Live gestart: {live_args.rate_hz} Hz, {live_args.seconds} s"
            else:
                text = "Live gestopt"
            await self.log(client, "info", text)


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
    args = parser.parse_args()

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
    simulator = Simulator(device_id, args.interval, rollback=args.rollback)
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


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        print("\nSimulator gestopt.")
