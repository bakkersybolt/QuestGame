"""tools/provision_device.py --code: sets the login code through the API after setting up the device.

The API is an `httpx.MockTransport` and the serial port a fake: no backend, no ESP32.
"""

import contextlib
import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import devtools  # noqa: E402 - lives in tools/, found through the path above
import provision_device  # noqa: E402 - idem

API = "http://backend.test/api/v1"


class FakeBackend:
    """Devices in memory: GET /devices, POST /devices and PUT /devices/<id>/login-code (409 when used)."""

    def __init__(self) -> None:
        self.devices: dict[str, dict] = {"kas": {"device_id": "kas", "login_code": "1111"}}
        self.calls: list[str] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/api/v1")
        self.calls.append(f"{request.method} {path}")
        if request.method == "GET" and path == "/devices":
            return httpx.Response(200, json=list(self.devices.values()))
        if request.method == "POST" and path == "/devices":
            device = {"device_id": "comm-1", "login_code": None}
            self.devices["comm-1"] = device
            credentials = {
                "device_id": "comm-1",
                "mqtt_username": "comm-1",
                "mqtt_password": "pw",
                "mqtt_uri": "",
            }
            return httpx.Response(201, json={**device, "credentials": credentials})
        if request.method == "PUT" and path.endswith("/login-code"):
            device_id = path.split("/")[2]
            code = json.loads(request.content)["login_code"]
            if any(d["login_code"] == code and d["device_id"] != device_id for d in self.devices.values()):
                return httpx.Response(409, json={"detail": "Deze code is al in gebruik"})
            self.devices[device_id]["login_code"] = code
            return httpx.Response(200, json=self.devices[device_id])
        return httpx.Response(404, json={"detail": "niet gevonden"})


@pytest.fixture
def backend(monkeypatch) -> FakeBackend:
    fake = FakeBackend()
    monkeypatch.setenv("APP_PASSWORD", "")
    monkeypatch.setattr(devtools, "_transport", httpx.MockTransport(fake.handle))
    monkeypatch.setattr(devtools, "_sessions", {})
    return fake


class FakePort:
    """The serial port of an ESP32 that is set up fine."""

    def __init__(self, **kwargs) -> None:
        self.written: list[bytes] = []

    def __enter__(self) -> "FakePort":
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def write(self, data: bytes) -> None:
        self.written.append(data)


@pytest.fixture
def esp32(monkeypatch) -> None:
    """Everything of main() that touches the USB port or the laptop, faked."""
    import serial

    monkeypatch.setattr(serial, "Serial", FakePort)
    monkeypatch.setattr(provision_device, "find_serial_port", lambda: "/dev/fake")
    monkeypatch.setattr(provision_device, "MonitorPaused", contextlib.nullcontext)
    monkeypatch.setattr(provision_device, "say_hello", lambda port: {"firmware": "0.4.2", "app": "questgame"})
    monkeypatch.setattr(provision_device, "read_reply", lambda port, key, timeout: {"provisioned": True})
    monkeypatch.setattr(provision_device, "ota_password", lambda: "")
    monkeypatch.setattr(provision_device, "lan_ip", lambda: "192.168.1.2")


def _run(monkeypatch, *args: str) -> int:
    argv = ["provision_device.py", "--api", API, "--wifi-ssid", "net", "--wifi-password", "pw", *args]
    monkeypatch.setattr(sys, "argv", argv)
    return provision_device.main()


@pytest.mark.parametrize("value", ["375", "37510", "37a1", ""])
def test_code_must_be_four_digits(value):
    with pytest.raises(Exception, match="4 cijfers"):
        provision_device.login_code(value)
    assert provision_device.login_code("0420") == "0420"


def test_with_code_sets_it_after_creating(backend, esp32, monkeypatch, capsys):
    assert _run(monkeypatch, "--name", "Communicator", "--code", "3751") == 0
    assert backend.calls == ["GET /devices", "POST /devices", "PUT /devices/comm-1/login-code"]
    assert backend.devices["comm-1"]["login_code"] == "3751"
    assert "Code 3751 gezet" in capsys.readouterr().out


def test_without_code_says_where_to_choose_it(backend, esp32, monkeypatch, capsys):
    assert _run(monkeypatch, "--name", "Communicator") == 0
    assert backend.calls == ["POST /devices"]
    assert "Kies een code op #9 Apparaten" in capsys.readouterr().out


def test_code_in_use_stops_before_setting_up(backend, esp32, monkeypatch, capsys):
    assert _run(monkeypatch, "--name", "Communicator", "--code", "1111") == 1
    assert backend.calls == ["GET /devices"]
    assert "al in gebruik bij 'kas'" in capsys.readouterr().err


def test_own_code_of_an_existing_device_is_fine(backend):
    provision_device.check_code_free(API, "1111", "kas")


def test_set_login_code_reports_a_conflict(backend, capsys):
    backend.devices["comm-1"] = {"device_id": "comm-1", "login_code": None}
    assert provision_device.set_login_code(API, "comm-1", "1111") == 1
    err = capsys.readouterr().err
    assert "409" in err and "Kies een code op #9 Apparaten" in err
