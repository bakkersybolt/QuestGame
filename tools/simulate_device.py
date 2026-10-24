"""A device without hardware: behaves like the firmware, so the app can be built and tested without an ESP32.

    backend/.venv/bin/python tools/simulate_device.py                 # device "simulator"
    backend/.venv/bin/python tools/simulate_device.py --device-id kas-2 --interval 2

Creates the device through the API (or gives an existing one a new password), connects to the broker with
its own account and then sends status, info, telemetry and logs, and answers commands with an ack.
Keep it in step with the firmware: a new message or command works here first (skill device-koppeling).
"""

import argparse
import asyncio
import json
import random
import sys
import time

import aiomqtt

from devtools import ApiError, api_url, contract, device_credentials, mqtt_port

FIRMWARE = "sim-0.1.0"
BOARD = "simulator"


def payload(**fields: object) -> str:
    return json.dumps({"v": contract.VERSION, **fields}, separators=(",", ":"))


class Simulator:
    def __init__(self, device_id: str, interval: float) -> None:
        self.device_id = device_id
        self.interval = interval
        self.started = time.monotonic()
        self.temperature = 20.0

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
        await client.publish(
            self.topic(contract.KIND_INFO), payload(firmware=FIRMWARE, board=BOARD), 1, retain=True
        )
        await client.subscribe(self.topic(contract.KIND_CMD), qos=contract.CMD_QOS)
        await self.log(client, "info", f"Simulator '{self.device_id}' verbonden")
        telemetry = asyncio.create_task(self.telemetry_loop(client))
        try:
            await self.command_loop(client)  # ends with MqttError when the connection drops
        finally:
            telemetry.cancel()

    async def telemetry_loop(self, client: aiomqtt.Client) -> None:
        while True:
            self.temperature += random.uniform(-0.3, 0.3)
            data = {
                "temperature": round(self.temperature, 2),
                "heap": random.randint(170_000, 190_000),
                "rssi": -60,
            }
            await client.publish(
                self.topic(contract.KIND_TELEMETRY), payload(uptime_ms=self.uptime_ms(), data=data)
            )
            await self.log(client, "debug", f"telemetrie verstuurd ({data['temperature']} °C)")
            await asyncio.sleep(self.interval)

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
        if not ok:
            await self.log(client, "warn", f"Commando '{command.name}' geweigerd: {error}")
        ack = payload(id=command.id, ok=ok, **({"error": error} if error else {}))
        await client.publish(self.topic(contract.KIND_ACK), ack, qos=1)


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
    args = parser.parse_args()

    try:
        creds = device_credentials(args.api, args.name or args.device_id, args.device_id)
    except ApiError as error:
        print(f"✗ {error}", file=sys.stderr)
        return 1

    device_id = creds["device_id"]
    simulator = Simulator(device_id, args.interval)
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
