"""Shared dependencies: the database session and who may do what (roles, sprint 5).

- `current_session`: the session from the cookie; with login off (no APP_PASSWORD, local development) a
  request without a valid cookie is the admin, and a player cookie (made with the code) is the player.
- `require_auth`: logged in (any role), else 401.
- `require_admin`: the admin, else 401 (no session) or 403 (a player).
- `require_player_or_admin`: the id of the player whose data this is: the player in the cookie, or for
  the admin the one player.

WebSockets cannot answer a handshake with an HTTP error: they accept first and then close with
`WS_UNAUTHORIZED` (4401) or `WS_FORBIDDEN` (4403), see `websocket_session` and friends.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.requests import HTTPConnection
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import ADMIN_SESSION, SESSION_COOKIE, Session, read_session
from app.db.session import get_db
from app.iot.service import IotService, get_iot
from app.services.player_setup import ensure_player

DbSession = Annotated[AsyncSession, Depends(get_db)]
# The MQTT side (broker, hub); replaceable in tests through `get_iot`
Iot = Annotated[IotService, Depends(get_iot)]

LOGIN_AGAIN = "Log opnieuw in"
ADMIN_ONLY = "Dit mag alleen de beheerder"

# Close codes of a WebSocket: no valid session cookie (the frontend goes to the login or start screen), or a
# player on an admin stream
WS_UNAUTHORIZED = 4401
WS_FORBIDDEN = 4403


def session_from_cookie(cookie: str | None) -> Session | None:
    """The session for this cookie value; with login off the admin when the cookie gives none."""
    session = read_session(cookie, settings.APP_PASSWORD)
    if session is None and not settings.auth_enabled:
        return ADMIN_SESSION
    return session


def is_authenticated(cookie: str | None) -> bool:
    """True if login is off, or the session cookie is valid for the current password (any role)."""
    return session_from_cookie(cookie) is not None


def current_session(connection: HTTPConnection) -> Session | None:
    """The session of this request or WebSocket; None = not logged in."""
    return session_from_cookie(connection.cookies.get(SESSION_COOKIE))


CurrentSession = Annotated[Session | None, Depends(current_session)]


def _logged_in(connection: HTTPConnection, session: Session | None) -> Session | None:
    """None for a WebSocket (it checks itself, after accepting); 401 for HTTP without a session."""
    if connection.scope["type"] == "websocket":
        return None
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, LOGIN_AGAIN)
    return session


NOT_BUILT = "Nog niet gebouwd"


def not_built() -> HTTPException:
    """501 for an endpoint stub of the sprint 5 foundation; the track that owns it replaces it."""
    return HTTPException(status.HTTP_501_NOT_IMPLEMENTED, NOT_BUILT)


async def require_auth(connection: HTTPConnection, session: CurrentSession) -> None:
    """Logged in with any role (401 otherwise). WebSockets check in the endpoint (`websocket_session`)."""
    _logged_in(connection, session)


async def require_admin(connection: HTTPConnection, session: CurrentSession) -> None:
    """Only the admin: 401 without a session, 403 "Dit mag alleen de beheerder" for a player.

    WebSockets check in the endpoint (`websocket_admin`).
    """
    checked = _logged_in(connection, session)
    if checked is not None and not checked.is_admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, ADMIN_ONLY)


async def require_player_or_admin(session: CurrentSession, db: DbSession) -> int:
    """The player id of the request: the player in the cookie, or the one player for the admin; 401 without a
    session. HTTP only: a WebSocket uses `websocket_player_id`."""
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, LOGIN_AGAIN)
    return await _player_id(session, db)


PlayerId = Annotated[int, Depends(require_player_or_admin)]


async def _player_id(session: Session, db: AsyncSession) -> int:
    if session.is_admin:
        return (await ensure_player(db)).id
    return session.player_id


def websocket_session(connection: HTTPConnection) -> Session | None:
    """For a WebSocket endpoint, after `accept()`: None = close with WS_UNAUTHORIZED."""
    return current_session(connection)


def websocket_authenticated(connection: HTTPConnection) -> bool:
    return websocket_session(connection) is not None


def websocket_admin(connection: HTTPConnection) -> int | None:
    """For an admin WebSocket, after `accept()`: None when allowed, else the close code (4401 or 4403)."""
    session = websocket_session(connection)
    if session is None:
        return WS_UNAUTHORIZED
    if not session.is_admin:
        return WS_FORBIDDEN
    return None


async def websocket_player_id(connection: HTTPConnection, db: AsyncSession) -> int | None:
    """For a player WebSocket (e.g. /console/stream), after `accept()`: the player id, or None = close with
    WS_UNAUTHORIZED."""
    session = websocket_session(connection)
    if session is None:
        return None
    return await _player_id(session, db)
