"""tools/devtools.py logs in with APP_PASSWORD before calling the API (httpx.MockTransport, no backend)."""

import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import devtools  # noqa: E402 - lives in tools/, found through the path above

API = "http://backend.test/api/v1"


@pytest.fixture
def fake_backend(monkeypatch):
    """A backend that wants the cookie of the password `geheim` on /devices."""
    calls: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url.path}")
        if request.url.path.endswith("/auth/login"):
            if json.loads(request.content) != {"password": "geheim"}:
                return httpx.Response(401, json={"detail": "Wachtwoord onjuist"})
            return httpx.Response(204, headers={"set-cookie": "questgame_session=ok; Path=/; HttpOnly"})
        if request.headers.get("cookie") != "questgame_session=ok":
            return httpx.Response(401, json={"detail": "Log opnieuw in"})
        return httpx.Response(200, json={"device_id": "kas"})

    monkeypatch.setattr(devtools, "_transport", httpx.MockTransport(handle))
    monkeypatch.setattr(devtools, "_sessions", {})
    return calls


def test_logs_in_once_and_sends_the_cookie(fake_backend, monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "geheim")
    assert devtools.api_request("GET", "/devices/kas", API) == {"device_id": "kas"}
    devtools.api_request("GET", "/devices/kas", API)
    assert fake_backend == ["POST /api/v1/auth/login", "GET /api/v1/devices/kas", "GET /api/v1/devices/kas"]


def test_wrong_password_is_a_clear_error(fake_backend, monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "fout")
    with pytest.raises(devtools.ApiError, match="Inloggen mislukt: 401"):
        devtools.api_request("GET", "/devices/kas", API)


def test_without_password_it_does_not_log_in(fake_backend, monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "")
    with pytest.raises(devtools.ApiError, match="401 Log opnieuw in"):
        devtools.api_request("GET", "/devices/kas", API)
    assert fake_backend == ["GET /api/v1/devices/kas"]


def test_password_from_backend_env(monkeypatch, tmp_path):
    monkeypatch.delenv("APP_PASSWORD", raising=False)
    (tmp_path / "backend").mkdir()
    (tmp_path / "backend" / ".env").write_text("DEBUG=True\nAPP_PASSWORD='uit-backend'\n", encoding="utf-8")
    (tmp_path / ".env").write_text("APP_PASSWORD=uit-root\n", encoding="utf-8")
    monkeypatch.setattr(devtools, "ROOT", tmp_path)
    assert devtools.app_password() == "uit-backend"
    (tmp_path / "backend" / ".env").unlink()
    assert devtools.app_password() == "uit-root"


def test_ota_password_from_root_env_and_environment(monkeypatch, tmp_path):
    monkeypatch.delenv("OTA_PASSWORD", raising=False)
    monkeypatch.setattr(devtools, "ROOT", tmp_path)
    assert devtools.ota_password() == ""  # no .env: OTA stays off
    (tmp_path / ".env").write_text("MQTT_PORT=1885\nOTA_PASSWORD='uit-root'\n", encoding="utf-8")
    assert devtools.ota_password() == "uit-root"
    monkeypatch.setenv("OTA_PASSWORD", "uit-shell")
    assert devtools.ota_password() == "uit-shell"
