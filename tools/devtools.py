"""Shared helpers for the tools: project settings, the backend API, the serial port and the laptop's address.

The tools run with the backend's virtualenv (`backend/.venv/bin/python tools/<tool>.py`) and import the
contract from the backend (app/iot/contract.py), so there is no second copy of it.
"""

import os
import socket
import sys
import time
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.iot import contract  # noqa: E402

__all__ = ["contract"]

# Created while a tool uses the USB port; `appcreator dev` stops reading the port meanwhile
MONITOR_PAUSE_FILE = ROOT / "firmware" / ".pio" / "monitor.pause"

# USB-serial chips on ESP32 boards: Silicon Labs CP210x, WCH CH340/CH9102, Espressif native USB, FTDI
ESP_USB_VENDORS = {0x10C4, 0x1A86, 0x303A, 0x0403}


def read_env() -> dict[str, str]:
    """The root .env (ports, broker account) with the environment on top."""
    values: dict[str, str] = {}
    path = ROOT / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key and not key.startswith("#"):
                values[key.strip()] = value.strip().strip("'\"")
    return {**values, **{k: v for k, v in os.environ.items() if k in values}}


def api_url() -> str:
    return f"http://localhost:{read_env().get('BACKEND_PORT', '8000')}/api/v1"


def mqtt_port() -> int:
    return int(read_env().get("MQTT_PORT", "1883"))


def lan_ip() -> str:
    """The address of this laptop in the local network (what an ESP32 on the same wifi can reach)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(("192.0.2.1", 9))  # no packet is sent; this only picks the outgoing interface
            return sock.getsockname()[0]
        except OSError:
            return "127.0.0.1"


class ApiError(RuntimeError):
    pass


BROKER_WAIT_S = 30  # the backend's first start: it reconnects once to the broker after getting its role


def _detail(response: httpx.Response) -> str:
    try:
        return str(response.json().get("detail", response.text))
    except ValueError:
        return response.text or response.reason_phrase


def _request(method: str, path: str, api: str, **kwargs: Any) -> dict[str, Any]:
    deadline = time.monotonic() + BROKER_WAIT_S
    waiting = False
    while True:
        try:
            response = httpx.request(method, f"{api}{path}", timeout=10, **kwargs)
        except httpx.ConnectError as error:
            raise ApiError(f"Backend niet bereikbaar op {api}. Draait `appcreator dev`?") from error
        # 503: the backend has no broker connection (yet); wait for it instead of giving up at once
        if response.status_code != 503 or time.monotonic() > deadline:
            break
        if not waiting:
            print("Backend wacht op de MQTT-broker…", file=sys.stderr)
            waiting = True
        time.sleep(2)
    if response.status_code >= 400:
        raise ApiError(f"{method} {path}: {response.status_code} {_detail(response)}")
    return response.json()


def device_credentials(api: str, name: str | None, device_id: str | None) -> dict[str, Any]:
    """Credentials for a device: a new password for an existing device_id, otherwise a new device."""
    if device_id:
        try:
            _request("GET", f"/devices/{device_id}", api)
        except ApiError:
            created = _request(
                "POST", "/devices", api, json={"name": name or device_id, "device_id": device_id}
            )
            return created["credentials"]
        return _request("POST", f"/devices/{device_id}/credentials", api)
    if not name:
        raise ApiError("Geef --name (nieuw apparaat) of --device-id (bestaand apparaat)")
    return _request("POST", "/devices", api, json={"name": name})["credentials"]


def find_serial_port() -> str:
    from serial.tools import list_ports

    ports = [p for p in list_ports.comports() if p.vid in ESP_USB_VENDORS]
    if not ports:
        raise RuntimeError("Geen ESP32 gevonden op USB. Sluit hem aan of geef --port.")
    if len(ports) > 1:
        names = ", ".join(p.device for p in ports)
        raise RuntimeError(f"Meerdere ESP32's gevonden ({names}); kies er een met --port.")
    return ports[0].device


class MonitorPaused:
    """Context manager: `appcreator dev` lets go of the USB port while this tool needs it."""

    def __enter__(self) -> "MonitorPaused":
        MONITOR_PAUSE_FILE.parent.mkdir(parents=True, exist_ok=True)
        MONITOR_PAUSE_FILE.write_text(str(os.getpid()), encoding="utf-8")
        time.sleep(1.5)  # the monitor checks the file every half second
        return self

    def __exit__(self, *exc: object) -> None:
        MONITOR_PAUSE_FILE.unlink(missing_ok=True)
