"""The console (#2 Controlescherm): GET /console, marking a message read, and the live signal
/console/stream.

Stubs from the sprint 5 foundation (501); track B builds them. Who may: the player and the admin.
"""

from fastapi import APIRouter, WebSocket, status

from app.api.deps import LOGIN_AGAIN, WS_UNAUTHORIZED, DbSession, PlayerId, not_built, websocket_player_id
from app.schemas.console import ConsoleRead

router = APIRouter()

NO_LINKED_DEVICE = "Nog geen communicator gekoppeld"
MESSAGE_NOT_FOUND = "Bericht niet gevonden"
NOT_BUILT_B = {501: {"description": "Nog niet gebouwd (sprint 5, track B)"}}


@router.get(
    "/console",
    response_model=ConsoleRead,
    summary="Alles voor het controlescherm",
    responses={409: {"description": NO_LINKED_DEVICE}, **NOT_BUILT_B},
)
async def get_console(player_id: PlayerId, db: DbSession) -> ConsoleRead:
    """Player, rank, energy, guardians, meters, open quest, last 20 messages and the linked communicator."""
    raise not_built()


@router.post(
    "/messages/{message_id}/read",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Bericht als gelezen markeren",
    responses={404: {"description": f"{MESSAGE_NOT_FOUND} (of van een andere speler)"}, **NOT_BUILT_B},
)
async def mark_message_read(message_id: int, player_id: PlayerId, db: DbSession) -> None:
    raise not_built()


@router.websocket("/console/stream")
async def console_stream(websocket: WebSocket, db: DbSession) -> None:
    """Sends `{"type": "console"}` when the console changed; the frontend then fetches GET /console again.

    Accepts first and then closes with 4401 without a valid cookie (a refusal before accepting reaches the
    browser as 1006).
    """
    await websocket.accept()
    player_id = await websocket_player_id(websocket, db)
    if player_id is None:
        await websocket.close(code=WS_UNAUTHORIZED, reason=LOGIN_AGAIN)
        return
    # Stub: track B keeps the connection open and passes on notify_console
    await websocket.close(code=status.WS_1011_INTERNAL_ERROR, reason="Nog niet gebouwd")
