"""The console (#2 Controlescherm): GET /console, marking a message read, and the live signal
/console/stream.

Who may: the player and the admin (the admin sees the one player).
"""

import asyncio
import contextlib
import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import LOGIN_AGAIN, WS_UNAUTHORIZED, DbSession, PlayerId, websocket_player_id
from app.iot.hub import Event
from app.iot.service import IotService, get_iot
from app.schemas.console import ConsoleRead
from app.services.console import (
    MessageNotFoundError,
    NoLinkedDeviceError,
    build_console_read,
    is_linked_to,
)
from app.services.console import mark_message_read as mark_read
from app.services.console_events import (
    console_listener,
    is_console_device_event,
    notify_console,
    signal_queue,
)

logger = logging.getLogger(__name__)

router = APIRouter()

Iot = Annotated[IotService, Depends(get_iot)]

NO_LINKED_DEVICE = "Nog geen communicator gekoppeld"
MESSAGE_NOT_FOUND = "Bericht niet gevonden"


@router.get(
    "/console",
    response_model=ConsoleRead,
    summary="Alles voor het controlescherm",
    responses={409: {"description": NO_LINKED_DEVICE}},
)
async def get_console(player_id: PlayerId, db: DbSession) -> ConsoleRead:
    """Player, rank, energy, guardians, meters, open quest, last 20 messages and the linked communicator."""
    try:
        return await build_console_read(db, player_id)
    except NoLinkedDeviceError:
        raise HTTPException(status.HTTP_409_CONFLICT, NO_LINKED_DEVICE) from None


@router.post(
    "/messages/{message_id}/read",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Bericht als gelezen markeren",
    responses={404: {"description": f"{MESSAGE_NOT_FOUND} (of van een andere speler)"}},
)
async def mark_message_read(message_id: int, player_id: PlayerId, db: DbSession) -> None:
    try:
        await mark_read(db, player_id, message_id)
    except MessageNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, MESSAGE_NOT_FOUND) from None
    # Other open consoles (a second tab) show it read too
    await notify_console(player_id)


async def _send_signals(websocket: WebSocket, signals: "asyncio.Queue[dict[str, str]]") -> None:
    while True:
        await websocket.send_json(await signals.get())


async def _forward_device_events(
    db: AsyncSession, player_id: int, events: "asyncio.Queue[Event]", signals: "asyncio.Queue[dict[str, str]]"
) -> None:
    """Online/offline and telemetry of the communicator linked to this player become a console signal."""
    while True:
        event = await events.get()
        if not is_console_device_event(event):
            continue
        try:
            if await is_linked_to(db, event["device_id"], player_id):
                signal_queue(signals)
        finally:
            # Do not keep a read transaction open for the lifetime of the connection
            await db.rollback()


async def _wait_for_disconnect(websocket: WebSocket) -> None:
    while (await websocket.receive())["type"] != "websocket.disconnect":
        pass


@router.websocket("/console/stream")
async def console_stream(websocket: WebSocket, db: DbSession, iot: Iot) -> None:
    """Sends `{"type": "console"}` when the console changed; the frontend then fetches GET /console again.

    The first signal comes right after connecting (fetch now; nothing is missed during a reconnect). Further
    signals: `notify_console` (linking, reset, a message read) and online/offline or new telemetry of the
    linked communicator.

    Accepts first and then closes with 4401 without a valid cookie (a refusal before accepting reaches the
    browser as 1006).
    """
    await websocket.accept()
    player_id = await websocket_player_id(websocket, db)
    if player_id is None:
        await websocket.close(code=WS_UNAUTHORIZED, reason=LOGIN_AGAIN)
        return
    await db.rollback()

    async with console_listener(player_id) as signals, iot.hub.subscribe() as events:
        signal_queue(signals)
        tasks = [
            asyncio.create_task(_send_signals(websocket, signals)),
            asyncio.create_task(_forward_device_events(db, player_id, events, signals)),
            asyncio.create_task(_wait_for_disconnect(websocket)),
        ]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        for task in done:
            error = task.exception()
            if error is not None and not isinstance(error, WebSocketDisconnect | RuntimeError):
                logger.warning("Controlescherm-stream gestopt: %s", error)
    with contextlib.suppress(RuntimeError):
        # Already closed by the browser in the normal case
        await websocket.close()
