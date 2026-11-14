"""Roles (sprint 5): admin with the password, player with the code of a communicator.

- A player gets 403 "Dit mag alleen de beheerder" on every admin endpoint, and may use the player endpoints.
- A cookie from before the roles (`<expiry>.<hmac>`) counts as admin until it expires.
- Login off (no APP_PASSWORD, local): without a cookie you are the admin; with a player cookie the player.
"""

import hashlib
import hmac
import time

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api.deps import ADMIN_ONLY, WS_FORBIDDEN, WS_UNAUTHORIZED, require_player_or_admin
from app.core.config import settings
from app.core.security import (
    ADMIN_SESSION,
    SESSION_COOKIE,
    SESSION_MAX_AGE_S,
    KeyedThrottle,
    Role,
    Session,
    make_session_token,
    read_session,
)
from app.iot.service import get_iot
from app.main import app
from tests.conftest import TEST_PASSWORD, player_cookie
from tests.factories import make_player

API = "/api/v1"

# Every admin endpoint (a representative call per router); a player gets 403 on all of them
ADMIN_CALLS = [
    ("POST", "/player/reset-onboarding"),
    ("GET", "/devices"),
    ("GET", "/devices/comm-1"),
    ("PUT", "/devices/comm-1/login-code"),
    ("POST", "/devices/comm-1/unlink"),
    ("PUT", "/devices/comm-1/compass"),
    ("POST", "/player/test-quest"),
    ("DELETE", "/player/test-quest"),
    ("GET", "/contract"),
    ("GET", "/play-area"),
    ("POST", "/play-area/map/refresh"),
    ("GET", "/play-area/playfield.json"),
    ("GET", "/play-area/yard-features"),
    ("GET", "/outings"),
    ("GET", "/outings/1"),
    ("POST", "/outings/1/evaluate"),
    ("GET", "/metrics/now"),
    ("GET", "/metrics/timeline"),
    ("GET", "/settings/game"),
    ("GET", "/settings/game/versions"),
    ("POST", "/settings/game/preview"),
    ("PUT", "/settings/game"),
    ("POST", "/settings/game/versions/1/restore"),
]
# The endpoints of the player (and the admin)
PLAYER_CALLS = [
    ("GET", "/player"),
    ("PUT", "/player"),
    ("GET", "/console"),
    ("POST", "/messages/1/read"),
    ("GET", "/player-map"),
    ("GET", "/play-area/map.svg"),
]
PLAYER_BODIES = {("PUT", "/player"): {"name": "Sam", "age": 9}}


def _old_token(password: str, expires: int) -> str:
    """A cookie value from before the roles: `<expiry>.<hmac of the expiry>`."""
    key = hashlib.sha256(f"questgame-session:{password}".encode()).digest()
    return f"{expires}.{hmac.new(key, str(expires).encode(), hashlib.sha256).hexdigest()}"


async def _call(http, method: str, path: str):
    return await http.request(method, f"{API}{path}", json=PLAYER_BODIES.get((method, path)))


@pytest.mark.parametrize(("method", "path"), ADMIN_CALLS)
async def test_player_gets_403_on_admin_endpoints(player_client, method, path):
    response = await _call(player_client, method, path)
    assert response.status_code == 403, response.text
    assert response.json()["detail"] == ADMIN_ONLY == "Dit mag alleen de beheerder"


@pytest.mark.parametrize(("method", "path"), PLAYER_CALLS)
async def test_player_may_use_player_endpoints(player_client, method, path):
    response = await _call(player_client, method, path)
    assert response.status_code not in (401, 403), response.text


@pytest.mark.parametrize(("method", "path"), PLAYER_CALLS + ADMIN_CALLS)
async def test_without_cookie_everything_is_401(anon_client, method, path):
    response = await _call(anon_client, method, path)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


@pytest.mark.parametrize(("method", "path"), PLAYER_CALLS)
async def test_admin_may_use_player_endpoints(client, method, path):
    response = await _call(client, method, path)
    assert response.status_code not in (401, 403), response.text


async def test_me_says_player(player_client):
    me = (await player_client.get(f"{API}/auth/me")).json()
    assert me == {"authenticated": True, "auth_enabled": True, "role": "player"}


async def test_old_cookie_is_admin(anon_client):
    anon_client.cookies.set(SESSION_COOKIE, _old_token(TEST_PASSWORD, int(time.time()) + 3600))
    assert (await anon_client.get(f"{API}/devices")).status_code == 200
    assert (await anon_client.get(f"{API}/auth/me")).json()["role"] == "admin"


async def test_expired_old_cookie_is_refused(anon_client):
    anon_client.cookies.set(SESSION_COOKIE, _old_token(TEST_PASSWORD, int(time.time()) - 1))
    assert (await anon_client.get(f"{API}/devices")).status_code == 401


async def test_logout_of_a_player_clears_the_cookie(player_client):
    response = await player_client.post(f"{API}/auth/logout")
    assert response.status_code == 204
    assert "max-age=0" in response.headers["set-cookie"].lower()


async def test_login_off_without_cookie_is_admin(open_client):
    assert (await open_client.get(f"{API}/devices")).status_code == 200
    me = (await open_client.get(f"{API}/auth/me")).json()
    assert me == {"authenticated": True, "auth_enabled": False, "role": "admin"}


async def test_login_off_with_player_cookie_is_player(open_client, db):
    player = await make_player(db)
    open_client.cookies.set(SESSION_COOKIE, player_cookie(player.id, password=""))
    assert (await open_client.get(f"{API}/auth/me")).json()["role"] == "player"
    assert (await open_client.get(f"{API}/devices")).status_code == 403
    # Logging out makes you the admin again
    open_client.cookies.clear()
    assert (await open_client.get(f"{API}/devices")).status_code == 200


async def test_admin_gets_the_one_player(db):
    player = await make_player(db)
    assert await require_player_or_admin(ADMIN_SESSION, db) == player.id
    assert await require_player_or_admin(Session(Role.PLAYER, 42), db) == 42


async def test_admin_without_player_gets_one_created(db):
    player_id = await require_player_or_admin(ADMIN_SESSION, db)
    assert player_id == (await require_player_or_admin(ADMIN_SESSION, db))


def test_session_token_round_trip():
    player = make_session_token(TEST_PASSWORD, Role.PLAYER, 7)
    assert read_session(player, TEST_PASSWORD) == Session(Role.PLAYER, 7)
    assert read_session(make_session_token(TEST_PASSWORD), TEST_PASSWORD) == ADMIN_SESSION
    # The admin never carries a player id
    assert make_session_token(TEST_PASSWORD, Role.ADMIN, 7).split(".")[2] == "0"
    # The empty password (local) is a valid key as well
    assert read_session(make_session_token("", Role.PLAYER, 1), "") == Session(Role.PLAYER, 1)


@pytest.mark.parametrize(
    "token",
    [
        # Role or player changed after signing
        make_session_token(TEST_PASSWORD, Role.PLAYER, 7).replace(".player.", ".admin.", 1),
        make_session_token(TEST_PASSWORD, Role.PLAYER, 7).replace(".7.", ".8.", 1),
        "9999999999.admin.0." + "0" * 64,
        "9999999999.root.0." + "0" * 64,
        "9999999999.player.x." + "0" * 64,
        "1.2.3",
        make_session_token(TEST_PASSWORD, Role.PLAYER, 7, now=time.time() - SESSION_MAX_AGE_S - 1),
        make_session_token("een-ander-wachtwoord", Role.PLAYER, 7),
    ],
    ids=["role", "player-id", "zeros", "unknown-role", "player-text", "three-parts", "expired", "password"],
)
def test_forged_or_expired_tokens_are_refused(token):
    assert read_session(token, TEST_PASSWORD) is None


def test_keyed_throttle_brakes_per_key():
    now = [0.0]
    throttle = KeyedThrottle(max_failures=2, window_s=60, clock=lambda: now[0])
    throttle.record_failure("comm-1")
    throttle.record_failure("comm-1")
    assert throttle.blocked("comm-1")
    assert not throttle.blocked("comm-2")
    now[0] = 61
    assert not throttle.blocked("comm-1")


def _ws(iot, cookie: str | None) -> TestClient:
    app.dependency_overrides[get_iot] = lambda: iot
    # Without `with`: the lifespan (database, broker) does not run
    return TestClient(app, cookies={SESSION_COOKIE: cookie} if cookie else None)


def test_devices_stream_refuses_a_player_with_4403(iot):
    try:
        with (
            pytest.raises(WebSocketDisconnect) as closed,
            _ws(iot, player_cookie(1)).websocket_connect(f"{API}/devices/stream") as ws,
        ):
            ws.receive_json()
        assert closed.value.code == WS_FORBIDDEN == 4403
    finally:
        app.dependency_overrides.clear()


def test_devices_stream_still_takes_the_old_cookie(iot):
    try:
        cookie = _old_token(settings.APP_PASSWORD, int(time.time()) + 3600)
        with _ws(iot, cookie).websocket_connect(f"{API}/devices/stream") as ws:
            assert ws.receive_json()["type"] == "hello"
    finally:
        app.dependency_overrides.clear()


def test_ws_unauthorized_is_4401():
    assert WS_UNAUTHORIZED == 4401
