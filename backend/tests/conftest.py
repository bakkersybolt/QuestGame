"""Shared fixtures: an in-memory database and a fake broker, so the tests need no Docker."""

import os

# Before the app is imported: the tests never connect to a real broker
os.environ["MQTT_ENABLED"] = "false"

from collections.abc import AsyncIterator, Iterator  # noqa: E402
from contextlib import asynccontextmanager  # noqa: E402
from typing import Any  # noqa: E402

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import models  # noqa: E402, F401 - registers the tables
from app.core.config import settings  # noqa: E402
from app.core.security import login_throttle  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_db  # noqa: E402
from app.iot import contract  # noqa: E402
from app.iot.broker import BrokerUnavailable  # noqa: E402
from app.iot.hub import Hub  # noqa: E402
from app.iot.service import get_iot  # noqa: E402
from app.main import app  # noqa: E402


class FakeBroker:
    """Records what the backend would send to the broker."""

    def __init__(self) -> None:
        self.connected = True
        self.dynsec_calls: list[list[dict[str, Any]]] = []
        self.commands: list[tuple[str, contract.Command]] = []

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


class FakeIot:
    def __init__(self) -> None:
        self.hub = Hub()
        self.broker = FakeBroker()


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


TEST_PASSWORD = "test-wachtwoord"


@pytest.fixture(autouse=True)
def auth_on(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """Login is on in every test (a test password), with a fresh login brake."""
    monkeypatch.setattr(settings, "APP_PASSWORD", TEST_PASSWORD)
    monkeypatch.setattr(settings, "DEBUG", True)
    login_throttle.reset()
    yield TEST_PASSWORD
    login_throttle.reset()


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
        app.dependency_overrides.clear()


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
