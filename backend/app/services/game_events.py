"""Game events (sprint 6b, plak 32): what happened in the game, append only (`game_events`).

`record_game_event` adds an event in the open transaction (the caller commits, together with the change it
describes). The session remembers the events it added; after the commit the caller sends them live with
`publish_pending_game_events(db, hub)` (`{"type": "game_event", ...}` on /devices/stream). A rollback forgets
them, so a change that did not happen is never published.
"""

import logging
from datetime import datetime
from typing import Any

from sqlalchemy import event as sa_event
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.iot.hub import Hub
from app.models.game_event import GameEvent, GameEventKind
from app.schemas.metrics import GameEventRead

logger = logging.getLogger(__name__)

GAME_EVENT_TYPE = "game_event"
_PENDING_KEY = "pending_game_events"


@sa_event.listens_for(Session, "after_rollback")
def _forget_pending(session: Session) -> None:
    session.info.pop(_PENDING_KEY, None)


async def record_game_event(
    db: AsyncSession,
    player_id: int,
    kind: GameEventKind,
    *,
    occurred_at: datetime,
    energy_before: int | None = None,
    energy_after: int | None = None,
    quest_id: int | None = None,
    outing_id: int | None = None,
    message_id: int | None = None,
    detail: dict[str, Any] | None = None,
) -> GameEvent:
    """Adds one event to the open transaction (no commit). Flush new quests or messages first, so their id
    is known."""
    game_event = GameEvent(
        player_id=player_id,
        occurred_at=occurred_at,
        kind=kind,
        energy_before=energy_before,
        energy_after=energy_after,
        quest_id=quest_id,
        outing_id=outing_id,
        message_id=message_id,
        detail=detail,
    )
    db.add(game_event)
    db.info.setdefault(_PENDING_KEY, []).append(game_event)
    return game_event


def build_game_event_read(game_event: GameEvent) -> GameEventRead:
    return GameEventRead.model_validate(game_event)


def game_event_message(game_event: GameEvent) -> dict[str, Any]:
    """The live message on /devices/stream."""
    return {"type": GAME_EVENT_TYPE, **build_game_event_read(game_event).model_dump(mode="json")}


async def publish_game_event(hub: Hub, game_event: GameEvent) -> None:
    """Sends one stored event live. Never raises: a live event must never break the change itself."""
    try:
        await hub.publish(game_event_message(game_event))
    except Exception:
        logger.exception("Spelgebeurtenis %s niet verstuurd", game_event.id)


async def publish_pending_game_events(db: AsyncSession, hub: Hub) -> int:
    """After the commit: sends the events this session stored since the last call, in order. Returns how
    many went out."""
    pending: list[GameEvent] = db.info.pop(_PENDING_KEY, [])
    sent = 0
    for game_event in pending:
        if not inspect(game_event).persistent:
            continue  # not stored (e.g. removed again before the commit)
        await publish_game_event(hub, game_event)
        sent += 1
    return sent
