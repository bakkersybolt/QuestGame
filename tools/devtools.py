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


def _parse_env(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key and not key.startswith("#"):
                values[key.strip()] = value.strip().strip("'\"")
    return values


def read_env() -> dict[str, str]:
    """The root .env (ports, broker account) with the environment on top."""
    values = _parse_env(ROOT / ".env")
    return {**values, **{k: v for k, v in os.environ.items() if k in values}}


def app_password() -> str:
    """APP_PASSWORD like the backend reads it: the environment, then backend/.env, then the root .env."""
    if "APP_PASSWORD" in os.environ:
        return os.environ["APP_PASSWORD"]
    for path in (ROOT / "backend" / ".env", ROOT / ".env"):
        value = _parse_env(path).get("APP_PASSWORD")
        if value is not None:
            return value
    return ""


OTA_PASSWORD_MAX_LEN = 64  # DeviceConfig.otaPassword in firmware/lib/provisioning/


def ota_password() -> str:
    """OTA_PASSWORD for updates over the network: the environment, then the root .env; "" when not set."""
    if "OTA_PASSWORD" in os.environ:
        return os.environ["OTA_PASSWORD"]
    return _parse_env(ROOT / ".env").get("OTA_PASSWORD", "")


def api_url() -> str:
    return f"http://localhost:{read_env().get('BACKEND_PORT', '8000')}/api/v1"


def mqtt_port() -> int:
    return int(read_env().get("MQTT_PORT", "1883"))


def mqtt_admin() -> dict[str, str]:
    """The broker's admin account like the backend reads it (MQTT_ADMIN_USER/PASSWORD, MQTT_HOST, MQTT_TLS):
    the root .env, then backend/.env, then the environment. Never print the password."""
    keys = ("MQTT_HOST", "MQTT_PORT", "MQTT_TLS", "MQTT_ADMIN_USER", "MQTT_ADMIN_PASSWORD")
    values = {**_parse_env(ROOT / ".env"), **_parse_env(ROOT / "backend" / ".env")}
    values |= {key: os.environ[key] for key in keys if key in os.environ}
    return {
        "host": values.get("MQTT_HOST") or "localhost",
        "port": values.get("MQTT_PORT") or "1883",
        "tls": values.get("MQTT_TLS", "false"),
        "username": values.get("MQTT_ADMIN_USER") or "admin",
        "password": values.get("MQTT_ADMIN_PASSWORD", ""),
    }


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


# One logged-in client per API address; tests replace the transport (httpx.MockTransport)
_sessions: dict[str, httpx.Client] = {}
_transport: httpx.BaseTransport | None = None


def _session(api: str) -> httpx.Client:
    """An HTTP client for the API that carries the session cookie (logs in first if APP_PASSWORD is set)."""
    if api in _sessions:
        return _sessions[api]
    http = httpx.Client(timeout=10, transport=_transport)
    password = app_password()
    if password:
        try:
            response = http.post(f"{api}/auth/login", json={"password": password})
        except httpx.ConnectError as error:
            raise ApiError(f"Backend niet bereikbaar op {api}. Draait `appcreator dev`?") from error
        if response.status_code >= 400:
            raise ApiError(
                f"Inloggen mislukt: {response.status_code} {_detail(response)}. "
                "Klopt APP_PASSWORD (omgeving of backend/.env)?"
            )
    _sessions[api] = http
    return http


def api_request(method: str, path: str, api: str, **kwargs: Any) -> dict[str, Any]:
    """A call to the backend API, logged in with APP_PASSWORD; waits for the broker on a 503 and raises
    ApiError on any other error. Used by the simulator helpers and `provision_device.py`."""
    http = _session(api)
    deadline = time.monotonic() + BROKER_WAIT_S
    waiting = False
    while True:
        try:
            response = http.request(method, f"{api}{path}", **kwargs)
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
            api_request("GET", f"/devices/{device_id}", api)
        except ApiError:
            created = api_request(
                "POST", "/devices", api, json={"name": name or device_id, "device_id": device_id}
            )
            return created["credentials"]
        return api_request("POST", f"/devices/{device_id}/credentials", api)
    if not name:
        raise ApiError("Geef --name (nieuw apparaat) of --device-id (bestaand apparaat)")
    return api_request("POST", "/devices", api, json={"name": name})["credentials"]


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
