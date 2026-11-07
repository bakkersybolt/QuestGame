"""Login with the one app password: cookie, brake, /auth/me, protected routes, WebSocket and startup check."""

import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api.deps import WS_UNAUTHORIZED
from app.core.config import settings
from app.core.security import (
    SESSION_COOKIE,
    SESSION_MAX_AGE_S,
    LoginThrottle,
    make_session_token,
    verify_session_token,
)
from app.iot.service import get_iot
from app.main import app, lifespan
from app.services.play_area_setup import check_auth_settings
from tests.conftest import TEST_PASSWORD

AUTH = "/api/v1/auth"


def set_cookie_header(response) -> str:
    return response.headers["set-cookie"].lower()


async def test_login_sets_the_session_cookie(anon_client):
    response = await anon_client.post(f"{AUTH}/login", json={"password": TEST_PASSWORD})
    assert response.status_code == 204
    header = set_cookie_header(response)
    assert header.startswith(f"{SESSION_COOKIE}=")
    assert "httponly" in header and "samesite=lax" in header and "path=/" in header
    assert f"max-age={SESSION_MAX_AGE_S}" in header
    assert "secure" not in header, "zonder DEBUG uit geen Secure, anders werkt http://localhost niet"
    assert verify_session_token(anon_client.cookies[SESSION_COOKIE], TEST_PASSWORD)


async def test_cookie_is_secure_without_debug(anon_client, monkeypatch):
    monkeypatch.setattr(settings, "DEBUG", False)
    response = await anon_client.post(f"{AUTH}/login", json={"password": TEST_PASSWORD})
    assert "secure" in set_cookie_header(response)


async def test_wrong_password_is_401(anon_client):
    response = await anon_client.post(f"{AUTH}/login", json={"password": "fout"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Wachtwoord onjuist"
    assert SESSION_COOKIE not in anon_client.cookies


async def test_missing_password_is_422(anon_client):
    assert (await anon_client.post(f"{AUTH}/login", json={})).status_code == 422


async def test_the_eleventh_failure_is_429(anon_client):
    for _ in range(10):
        assert (await anon_client.post(f"{AUTH}/login", json={"password": "fout"})).status_code == 401
    response = await anon_client.post(f"{AUTH}/login", json={"password": "fout"})
    assert response.status_code == 429
    assert response.json()["detail"] == "Te veel pogingen, wacht een minuut"
    # The brake also holds the right password back, otherwise guessing could go on
    assert (await anon_client.post(f"{AUTH}/login", json={"password": TEST_PASSWORD})).status_code == 429


def test_the_brake_lifts_after_a_minute():
    now = [1000.0]
    throttle = LoginThrottle(max_failures=2, window_s=60, clock=lambda: now[0])
    throttle.record_failure()
    throttle.record_failure()
    assert throttle.blocked()
    now[0] += 61
    assert not throttle.blocked()


async def test_logout_clears_the_cookie(client):
    assert (await client.get("/api/v1/devices")).status_code == 200
    response = await client.post(f"{AUTH}/logout")
    assert response.status_code == 204
    assert 'questgame_session=""' in response.headers["set-cookie"] or "max-age=0" in set_cookie_header(
        response
    )
    assert (await client.get("/api/v1/devices")).status_code == 401


async def test_expired_cookie_is_refused(anon_client):
    expired = make_session_token(TEST_PASSWORD, now=time.time() - SESSION_MAX_AGE_S - 1)
    anon_client.cookies.set(SESSION_COOKIE, expired)
    response = await anon_client.get("/api/v1/devices")
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


@pytest.mark.parametrize(
    "token",
    [
        "kapot",
        "9999999999.",
        "9999999999." + "0" * 64,
        make_session_token("een-ander-wachtwoord"),
        # A valid signature with a changed expiry
        "9999999999." + make_session_token(TEST_PASSWORD).partition(".")[2],
    ],
    ids=["garbage", "no-signature", "zero-signature", "other-password", "changed-expiry"],
)
async def test_forged_cookie_is_refused(anon_client, token):
    anon_client.cookies.set(SESSION_COOKIE, token)
    assert (await anon_client.get("/api/v1/devices")).status_code == 401


async def test_me_logged_in(client):
    assert (await client.get(f"{AUTH}/me")).json() == {
        "authenticated": True,
        "auth_enabled": True,
        "role": "admin",
    }


async def test_me_without_cookie(anon_client):
    response = await anon_client.get(f"{AUTH}/me")
    assert response.status_code == 200
    assert response.json() == {"authenticated": False, "auth_enabled": True, "role": None}


async def test_me_with_login_off(open_client):
    assert (await open_client.get(f"{AUTH}/me")).json() == {
        "authenticated": True,
        "auth_enabled": False,
        "role": "admin",
    }


async def test_login_with_login_off_sets_no_cookie(open_client):
    response = await open_client.post(f"{AUTH}/login", json={"password": "wat-dan-ook"})
    assert response.status_code == 204
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("path", ["/api/v1/devices", "/api/v1/contract"])
async def test_routes_need_the_cookie(anon_client, path):
    response = await anon_client.get(path)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


async def test_health_needs_no_cookie(anon_client):
    assert (await anon_client.get("/api/v1/health")).status_code == 200


async def test_everything_is_open_with_login_off(open_client):
    assert (await open_client.get("/api/v1/devices")).status_code == 200
    assert (await open_client.get("/api/v1/contract")).status_code == 200


def _stream_client(iot, cookie: str | None) -> TestClient:
    app.dependency_overrides[get_iot] = lambda: iot
    # Without `with`: the lifespan (database, broker) does not run
    return TestClient(app, cookies={SESSION_COOKIE: cookie} if cookie else None)


def test_stream_without_cookie_closes_with_4401(iot):
    try:
        with (
            pytest.raises(WebSocketDisconnect) as closed,
            _stream_client(iot, None).websocket_connect("/api/v1/devices/stream") as ws,
        ):
            ws.receive_json()
        assert closed.value.code == WS_UNAUTHORIZED == 4401
    finally:
        app.dependency_overrides.clear()


def test_stream_with_cookie_says_hello(iot):
    try:
        http = _stream_client(iot, make_session_token(TEST_PASSWORD))
        with http.websocket_connect("/api/v1/devices/stream") as ws:
            assert ws.receive_json()["type"] == "hello"
    finally:
        app.dependency_overrides.clear()


def test_startup_refuses_no_password_without_debug(monkeypatch):
    monkeypatch.setattr(settings, "APP_PASSWORD", "")
    monkeypatch.setattr(settings, "DEBUG", False)
    with pytest.raises(RuntimeError, match="APP_PASSWORD"):
        check_auth_settings()


@pytest.mark.parametrize(("password", "debug"), [("", True), (TEST_PASSWORD, False), (TEST_PASSWORD, True)])
def test_startup_allows_the_other_combinations(monkeypatch, password, debug):
    monkeypatch.setattr(settings, "APP_PASSWORD", password)
    monkeypatch.setattr(settings, "DEBUG", debug)
    check_auth_settings()


async def test_lifespan_runs_the_check_before_the_database(monkeypatch):
    """The check comes first: the app must not even touch the database without a password."""
    monkeypatch.setattr(settings, "APP_PASSWORD", "")
    monkeypatch.setattr(settings, "DEBUG", False)
    with pytest.raises(RuntimeError, match="APP_PASSWORD"):
        async with lifespan(app):
            pass
