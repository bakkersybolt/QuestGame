"""Set up an ESP32 over USB: wifi, broker address and its own broker account, stored in its flash (NVS).

    backend/.venv/bin/python tools/provision_device.py --name "Kas links"     # new device
    backend/.venv/bin/python tools/provision_device.py --name "Kas links" --code 3751  # with login code
    backend/.venv/bin/python tools/provision_device.py --device-id kas-links  # again (new password)

--code sets the 4-digit code the player logs in with (PUT /devices/<id>/login-code) after the device is
set up; without it, choose the code later on #9 Apparaten.

Needs: the firmware on the ESP32 (`appcreator flash`) and the backend running (`appcreator dev`).
The broker address is this laptop in the local network (mqtt://<ip>:<MQTT_PORT>); in development the firmware
also finds the broker itself via mDNS when the laptop gets another address. For production pass
--broker-uri wss://<domain>/mqtt (or set MQTT_PUBLIC_URI in the backend).
OTA_PASSWORD from the root .env (or the environment) is stored too, so `pio run -e ota -t upload` works;
without it, updates over the network stay off on the device.
While this runs, `appcreator dev` stops reading the USB port.
"""

import argparse
import getpass
import json
import re
import sys
import time

from devtools import (
    OTA_PASSWORD_MAX_LEN,
    ApiError,
    MonitorPaused,
    api_request,
    api_url,
    device_credentials,
    find_serial_port,
    lan_ip,
    mqtt_port,
    ota_password,
)

BAUD = 115200
TIMEOUT_S = 15

CHOOSE_CODE = "Kies een code op #9 Apparaten"


def login_code(value: str) -> str:
    """argparse type for --code: exactly 4 digits."""
    if not re.fullmatch(r"[0-9]{4}", value):
        raise argparse.ArgumentTypeError("precies 4 cijfers, bijv. 3751")
    return value


def check_code_free(api: str, code: str, device_id: str | None) -> None:
    """ApiError when another device already has this code, before anything is set up."""
    for device in api_request("GET", "/devices", api):
        if device.get("login_code") == code and device.get("device_id") != device_id:
            raise ApiError(f"Code {code} is al in gebruik bij '{device['device_id']}'; kies een andere")


def set_login_code(api: str, device_id: str, code: str | None) -> int:
    """Sets the code after setting up (or reports how to choose one); returns the exit code."""
    if code is None:
        print(f"  Nog geen code om mee in te loggen: {CHOOSE_CODE} (of gebruik --code).")
        return 0
    try:
        api_request("PUT", f"/devices/{device_id}/login-code", api, json={"login_code": code})
    except ApiError as error:
        print(f"✗ Code niet gezet: {error}. {CHOOSE_CODE}.", file=sys.stderr)
        return 1
    print(f"✓ Code {code} gezet: de speler logt in via /c/{device_id}.")
    return 0


def read_reply(port, key: str, timeout: float) -> dict | None:
    """Reads lines until a JSON object with `key` arrives; prints the other lines (logs of the device)."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        line = port.readline().decode("utf-8", errors="replace").strip()
        if not line:
            continue
        if line.startswith("{"):
            try:
                data = json.loads(line)
            except ValueError:
                data = {}
            if key in data:
                return data
        print(f"  [esp32] {line}")
    return None


def say_hello(port) -> dict:
    """Keep asking until the firmware answers (it may just be starting)."""
    deadline = time.monotonic() + TIMEOUT_S
    while time.monotonic() < deadline:
        port.write(b'{"hello":true}\n')
        reply = read_reply(port, "hello", 1.5)
        if reply:
            return reply["hello"]
    raise RuntimeError(
        "Geen antwoord van de firmware. Is de firmware van deze app geflasht (appcreator flash)?"
    )


def main() -> int:
    import serial

    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--name", help="naam van een nieuw apparaat")
    parser.add_argument(
        "--device-id", help="bestaand apparaat opnieuw instellen (krijgt een nieuw wachtwoord)"
    )
    parser.add_argument("--port", help="seriële poort (standaard: de enige aangesloten ESP32)")
    parser.add_argument("--wifi-ssid", help="naam van het wifi-netwerk")
    parser.add_argument("--wifi-password", help="wachtwoord (standaard: wordt gevraagd)")
    parser.add_argument(
        "--broker-uri", help="broker voor het apparaat (standaard: mqtt://<deze laptop>:<MQTT_PORT>)"
    )
    parser.add_argument("--api", default=api_url(), help="adres van de backend-API")
    parser.add_argument(
        "--code", type=login_code, help="code van 4 cijfers om mee in te loggen (anders later kiezen op #9)"
    )
    args = parser.parse_args()
    if not args.name and not args.device_id:
        parser.error("geef --name (nieuw apparaat) of --device-id (bestaand apparaat)")
    if args.code:
        try:
            check_code_free(args.api, args.code, args.device_id)
        except ApiError as error:
            print(f"✗ {error}", file=sys.stderr)
            return 1

    ota = ota_password()
    if len(ota) > OTA_PASSWORD_MAX_LEN:
        print(
            f"✗ OTA_PASSWORD is langer dan {OTA_PASSWORD_MAX_LEN} tekens; kies een korter.", file=sys.stderr
        )
        return 1
    if not ota:
        print(
            "! Geen OTA_PASSWORD in .env: bijwerken via wifi (pio run -e ota) staat uit op dit apparaat.",
            file=sys.stderr,
        )

    ssid = args.wifi_ssid or input("Wifi-netwerk (2,4 GHz): ").strip()
    wifi_password = (
        args.wifi_password if args.wifi_password is not None else getpass.getpass("Wifi-wachtwoord: ")
    )

    try:
        port_name = args.port or find_serial_port()
        port = serial.Serial(baudrate=BAUD, timeout=0.2)
        port.port = port_name
        # DTR/RTS low before opening: otherwise the auto-reset circuit of many boards keeps the ESP32 in reset
        port.dtr = False
        port.rts = False
        with MonitorPaused(), port:  # `with` opens the port
            print(f"Verbinden met {port_name}...")
            hello = say_hello(port)
            print(f"✓ Firmware {hello.get('firmware')} van '{hello.get('app')}' gevonden")

            creds = device_credentials(args.api, args.name, args.device_id)
            broker_uri = args.broker_uri or creds.get("mqtt_uri") or f"mqtt://{lan_ip()}:{mqtt_port()}"
            message = {
                "provision": {
                    "wifi_ssid": ssid,
                    "wifi_password": wifi_password,
                    "mqtt_uri": broker_uri,
                    "device_id": creds["device_id"],
                    "mqtt_username": creds["mqtt_username"],
                    "mqtt_password": creds["mqtt_password"],
                }
            }
            if ota:
                message["provision"]["ota_password"] = ota
            port.write((json.dumps(message, separators=(",", ":")) + "\n").encode())
            reply = read_reply(port, "provisioned", TIMEOUT_S)
    except (ApiError, RuntimeError, serial.SerialException) as error:
        print(f"✗ {error}", file=sys.stderr)
        return 1

    if not reply or not reply.get("provisioned"):
        detail = f"{reply.get('error')} {reply.get('field', '')}".strip() if reply else "geen antwoord"
        print(f"✗ Instellen mislukt: {detail}", file=sys.stderr)
        return 1
    print(f"✓ '{creds['device_id']}' ingesteld met broker {broker_uri}; het apparaat start opnieuw.")
    if ota:
        print(
            f"  OTA staat aan: zet OTA_HOST={creds['device_id']}.local in .env "
            "voor `pio run -e ota -t upload`."
        )
    print("  Kijk in `appcreator dev` of het online komt, of open Apparaten in de app.")
    return set_login_code(args.api, creds["device_id"], args.code)


if __name__ == "__main__":
    sys.exit(main())
