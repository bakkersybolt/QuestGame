"""Contract of GET /api/v1/console, POST /api/v1/messages/{id}/read and WS /api/v1/console/stream (owner:
track B). The foundation expects 501 (and a closed stream); track B replaces those tests with the success
cases and the rows of the error code table (409, 404)."""

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api.deps import WS_UNAUTHORIZED
from app.core.security import SESSION_COOKIE
from app.db.session import get_db
from app.iot.service import get_iot
from app.main import app
from tests.conftest import player_cookie

ENDPOINTS = [
    ("GET", "/api/v1/console"),
    ("POST", "/api/v1/messages/1/read"),
]


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_stub_answers_501_for_the_player(player_client, method, path):
    assert (await player_client.request(method, path)).status_code == 501


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_stub_answers_501_for_the_admin(client, method, path):
    assert (await client.request(method, path)).status_code == 501


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_endpoint_needs_the_cookie(anon_client, method, path):
    response = await anon_client.request(method, path)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


def test_openapi_documents_the_error_codes():
    paths = app.openapi()["paths"]
    assert {"200", "409"} <= set(paths["/api/v1/console"]["get"]["responses"])
    assert {"204", "404"} <= set(paths["/api/v1/messages/{message_id}/read"]["post"]["responses"])


@pytest.fixture
def stream_client(session_maker, iot):
    async def override_db():
        async with session_maker() as session:
            yield session

    def make(cookie: str | None) -> TestClient:
        # Without `with`: the lifespan (database, broker) does not run
        return TestClient(app, cookies={SESSION_COOKIE: cookie} if cookie else None)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_iot] = lambda: iot
    yield make
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_iot, None)


def test_stream_without_cookie_closes_with_4401(stream_client):
    with (
        pytest.raises(WebSocketDisconnect) as closed,
        stream_client(None).websocket_connect("/api/v1/console/stream") as ws,
    ):
        ws.receive_json()
    assert closed.value.code == WS_UNAUTHORIZED


def test_stub_stream_closes_for_the_player(stream_client):
    with (
        pytest.raises(WebSocketDisconnect) as closed,
        stream_client(player_cookie(1)).websocket_connect("/api/v1/console/stream") as ws,
    ):
        ws.receive_json()
    assert closed.value.code == 1011
