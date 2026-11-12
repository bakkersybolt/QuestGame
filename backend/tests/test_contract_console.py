"""Contract of GET /api/v1/console, POST /api/v1/messages/{id}/read and WS /api/v1/console/stream (owner:
track B): the success cases and the rows of the error code table (409, 404, 401, 4401)."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from starlette.websockets import WebSocketDisconnect

from app.api.deps import WS_UNAUTHORIZED
from app.core.security import SESSION_COOKIE
from app.db.session import get_db
from app.iot.service import get_iot
from app.main import app
from app.models.log import LogChunk
from app.models.message import Message
from app.models.player import Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.services.player_setup import ensure_player
from app.services.quest_catalog import ONBOARDING_SERIES
from tests.conftest import player_cookie
from tests.factories import make_linked_player, make_log_session

ENDPOINTS = [
    ("GET", "/api/v1/console"),
    ("POST", "/api/v1/messages/1/read"),
]


async def test_console_for_the_linked_player(player_client, db):
    await make_linked_player(db, player=await db.get(Player, player_client.player_id))
    response = await player_client.get("/api/v1/console")
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "player",
        "rank",
        "guardians",
        "meters",
        "quest",
        "messages",
        "device",
        "sync",
        "series",
        "fully_charged",
    }
    assert body["player"]["id"] == player_client.player_id
    assert body["quest"]["parent_quest_id"] is None


async def test_console_has_the_sync_series_and_fully_charged_fields(player_client, db):
    # Right after linking: nothing received, the first quest is not part of the series, not fully charged
    await make_linked_player(db, player=await db.get(Player, player_client.player_id))
    body = (await player_client.get("/api/v1/console")).json()
    assert body["sync"] == {"receiving": False, "chunks_pending": 0, "last_chunk_at": None}
    assert body["series"] is None
    assert body["fully_charged"] is False


async def test_console_in_the_series_with_a_log_coming_in(player_client, db):
    player, device = await make_linked_player(db, player=await db.get(Player, player_client.player_id))
    first = await db.scalar(select(Quest).where(Quest.status == QuestStatus.OPEN))
    first.status = QuestStatus.COMPLETED
    step = ONBOARDING_SERIES[1]
    db.add(
        Quest(
            player_id=player.id,
            source=QuestSource.ONBOARDING,
            quest_type=step.quest_type,
            params=dict(step.params),
            instruction=step.instruction,
            energy_reward=step.energy_reward,
            status=QuestStatus.OPEN,
        )
    )
    session = await make_log_session(db, device)
    received_at = datetime.now(UTC) - timedelta(seconds=30)
    db.add(LogChunk(log_session_id=session.id, seq=0, start_ms=4000, payload={}, received_at=received_at))
    await db.commit()

    body = (await player_client.get("/api/v1/console")).json()
    # a chunk without a receiving outing (at home) is no "Log komt binnen"
    assert body["sync"]["receiving"] is False
    assert body["sync"]["chunks_pending"] == 0
    assert body["sync"]["last_chunk_at"].endswith("Z")
    assert body["series"] == {"step": 2, "total": 3}
    assert body["quest"]["parent_quest_id"] is None
    assert body["fully_charged"] is False


async def test_console_for_the_admin(client, db):
    # The admin sees the one player
    await make_linked_player(db, player=await ensure_player(db))
    assert (await client.get("/api/v1/console")).status_code == 200


async def test_console_without_link_is_409(player_client):
    response = await player_client.get("/api/v1/console")
    assert response.status_code == 409
    assert response.json()["detail"] == "Nog geen communicator gekoppeld"


async def test_read_own_message_is_204(player_client, db):
    await make_linked_player(db, player=await db.get(Player, player_client.player_id))
    message = (await db.scalars(select(Message))).one()
    response = await player_client.post(f"/api/v1/messages/{message.id}/read")
    assert response.status_code == 204
    assert response.content == b""


async def test_read_unknown_message_is_404(player_client):
    response = await player_client.post("/api/v1/messages/999/read")
    assert response.status_code == 404
    assert response.json()["detail"] == "Bericht niet gevonden"


@pytest.mark.parametrize(("method", "path"), ENDPOINTS)
async def test_endpoint_needs_the_cookie(anon_client, method, path):
    response = await anon_client.request(method, path)
    assert response.status_code == 401
    assert response.json()["detail"] == "Log opnieuw in"


def test_openapi_documents_the_error_codes():
    paths = app.openapi()["paths"]
    console = paths["/api/v1/console"]["get"]["responses"]
    read = paths["/api/v1/messages/{message_id}/read"]["post"]["responses"]
    assert {"200", "409"} <= set(console)
    assert {"204", "404"} <= set(read)
    assert "501" not in console
    assert "501" not in read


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


def test_stream_greets_the_player_with_a_signal(stream_client):
    with stream_client(player_cookie(1)).websocket_connect("/api/v1/console/stream") as ws:
        assert ws.receive_json() == {"type": "console"}
