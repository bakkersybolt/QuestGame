"""Shared fixtures: an in-memory database and a fake broker, so the tests need no Docker."""

import os

# Before the app is imported: the tests never connect to a real broker
os.environ["MQTT_ENABLED"] = "false"

from collections.abc import AsyncIterator, Callable, Iterator  # noqa: E402
from contextlib import asynccontextmanager  # noqa: E402
from datetime import UTC, datetime  # noqa: E402
from typing import Any  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402
from freezegun import freeze_time  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import models  # noqa: E402, F401 - registers the tables
from app.core.config import settings  # noqa: E402
from app.core.security import (  # noqa: E402
    SESSION_COOKIE,
    Role,
    login_throttle,
    make_session_token,
    player_login_throttle,
)
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.iot import contract  # noqa: E402
from app.iot.broker import BrokerUnavailable  # noqa: E402
from app.iot.hub import Hub  # noqa: E402
from app.iot.journal import MessageJournal  # noqa: E402
from app.iot.service import get_iot  # noqa: E402
from app.main import app  # noqa: E402
from app.services.geocoding import nominatim_limiter  # noqa: E402
from app.services.http import get_http_client  # noqa: E402
from app.services.player_setup import ensure_player  # noqa: E402
from app.services.weather import weather_client  # noqa: E402


class FakeBroker:
    """Records what the backend would send to the broker."""

    def __init__(self) -> None:
        self.connected = True
        self.dynsec_calls: list[list[dict[str, Any]]] = []
        self.commands: list[tuple[str, contract.Command]] = []
        # Every publish (e.g. the retained mode): (topic, payload, qos, retain)
        self.published: list[tuple[str, dict[str, Any], int, bool]] = []

    async def dynsec(
        self, commands: list[dict[str, Any]], ignore_errors: bool = False
    ) -> list[dict[str, Any]]:
        if not self.connected:
            raise BrokerUnavailable("test: broker weg")
        self.dynsec_calls.append(commands)
        return [{"command": c["command"]} for c in commands]

    async def send_command(self, device_id: str, command: contract.Command) -> None:
        if not self.connected:
            raise BrokerUnavailable("test: broker weg")
        self.commands.append((device_id, command))

    async def publish(self, topic: str, payload: dict[str, Any], qos: int = 1, retain: bool = False) -> None:
        if not self.connected:
            raise BrokerUnavailable("test: broker weg")
        self.published.append((topic, payload, qos, retain))

    def modes(self) -> list[tuple[str, str]]:
        """The published modes as (device_id, mode), in order; all of them must be retained with QoS 1."""
        result = []
        for topic, payload, qos, retain in self.published:
            parsed = contract.parse_topic(topic)
            if parsed and parsed[1] == contract.KIND_MODE:
                assert (qos, retain) == (contract.MODE_QOS, contract.MODE_RETAIN), topic
                result.append((parsed[0], payload["mode"]))
        return result


class FakeIot:
    def __init__(self) -> None:
        self.hub = Hub()
        self.journal = MessageJournal()
        self.broker = FakeBroker()


FROZEN_NOW = datetime(2026, 11, 8, 12, 0, tzinfo=UTC)


@pytest.fixture
def frozen_now() -> Iterator[datetime]:
    """Opt-in: freeze Python's clock at `FROZEN_NOW` (`datetime.now`, `utcnow()` helpers).

    `real_asyncio=True` keeps the event loop on the real monotonic clock. Columns with
    `server_default=func.now()` take the database clock and are NOT frozen.
    """
    with freeze_time(FROZEN_NOW, real_asyncio=True):
        yield FROZEN_NOW


@pytest.fixture
async def session_maker() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(
        "sqlite+aiosqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def db(session_maker) -> AsyncIterator[AsyncSession]:
    async with session_maker() as session:
        yield session


@pytest.fixture
def iot() -> FakeIot:
    return FakeIot()


HttpHandler = Callable[[httpx.Request], httpx.Response]


def _offline(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"unexpected request to {request.url}")


class MockHttp:
    """The answers of Nominatim and Overpass in a test: `mock_http(handler)` installs a handler and returns
    the list of requests it receives. Until then every request fails the test (no test goes online)."""

    def __init__(self) -> None:
        self.handler: HttpHandler = _offline
        self.requests: list[httpx.Request] = []

    def __call__(self, handler: HttpHandler) -> list[httpx.Request]:
        self.handler = handler
        self.requests = []
        return self.requests

    def dispatch(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return self.handler(request)


@pytest.fixture(autouse=True)
def mock_http() -> Iterator[MockHttp]:
    """`get_http_client` (Nominatim and Overpass) on an `httpx.MockTransport`, in every test; plus a fresh
    Nominatim rate limiter, so a test never waits for the previous one."""
    mock = MockHttp()

    async def override() -> AsyncIterator[httpx.AsyncClient]:
        async with httpx.AsyncClient(transport=httpx.MockTransport(mock.dispatch)) as http:
            yield http

    nominatim_limiter.reset()
    app.dependency_overrides[get_http_client] = override
    yield mock
    app.dependency_overrides.pop(get_http_client, None)
    nominatim_limiter.reset()


@pytest.fixture(autouse=True)
def weather_offline() -> Iterator[None]:
    """Open-Meteo never goes online in a test: `weather_client` answers 503 (score without weather). A test
    that wants weather sets its own `weather_client.transport` (e.g. `open_meteo` in test_log_sync.py)."""
    weather_client.reset()
    weather_client.transport = httpx.MockTransport(lambda _request: httpx.Response(503))
    yield
    weather_client.transport = None
    weather_client.reset()


TEST_PASSWORD = "test-wachtwoord"


@pytest.fixture(autouse=True)
def auth_on(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """Login is on in every test (a test password), with fresh login brakes (admin and per communicator)."""
    monkeypatch.setattr(settings, "APP_PASSWORD", TEST_PASSWORD)
    monkeypatch.setattr(settings, "DEBUG", True)
    login_throttle.reset()
    player_login_throttle.reset()
    yield TEST_PASSWORD
    login_throttle.reset()
    player_login_throttle.reset()


@asynccontextmanager
async def _http(session_maker, iot) -> AsyncIterator[AsyncClient]:
    async def override_db() -> AsyncIterator[AsyncSession]:
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_iot] = lambda: iot
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            yield http
    finally:
        # Only its own overrides: `mock_http` removes its own
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_iot, None)


@pytest.fixture
async def anon_client(session_maker, iot) -> AsyncIterator[AsyncClient]:
    """Login is on, but this client has no session cookie."""
    async with _http(session_maker, iot) as http:
        yield http


@pytest.fixture
async def client(session_maker, iot) -> AsyncIterator[AsyncClient]:
    """A logged-in client (login on, session cookie from POST /auth/login)."""
    async with _http(session_maker, iot) as http:
        response = await http.post("/api/v1/auth/login", json={"password": TEST_PASSWORD})
        assert response.status_code == 204, response.text
        yield http


@pytest.fixture
async def open_client(session_maker, iot, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[AsyncClient]:
    """Login off: no APP_PASSWORD with DEBUG on (local development)."""
    monkeypatch.setattr(settings, "APP_PASSWORD", "")
    async with _http(session_maker, iot) as http:
        yield http


def player_cookie(player_id: int, password: str = TEST_PASSWORD) -> str:
    """The value of a player session cookie, as POST /auth/player-login sets it."""
    return make_session_token(password, Role.PLAYER, player_id)


@pytest.fixture
async def player_client(session_maker, iot) -> AsyncIterator[AsyncClient]:
    """Login on, with the cookie of the one player (created like at startup); `player_client.player_id`."""
    async with session_maker() as session:
        player = await ensure_player(session)
    async with _http(session_maker, iot) as http:
        http.cookies.set(SESSION_COOKIE, player_cookie(player.id))
        http.player_id = player.id  # type: ignore[attr-defined]  # handy for the tests, not part of httpx
        yield http
