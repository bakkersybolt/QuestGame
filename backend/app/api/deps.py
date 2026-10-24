from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.requests import HTTPConnection
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import SESSION_COOKIE, verify_session_token
from app.db.session import get_db

DbSession = Annotated[AsyncSession, Depends(get_db)]

LOGIN_AGAIN = "Log opnieuw in"


def is_authenticated(cookie: str | None) -> bool:
    """True if login is off, or the session cookie is valid for the current password."""
    return not settings.auth_enabled or verify_session_token(cookie, settings.APP_PASSWORD)


async def require_auth(connection: HTTPConnection) -> None:
    """Every route except /health and /auth/* needs a valid session cookie (when login is on).

    WebSockets check the cookie in the endpoint itself (`websocket_authenticated`): a browser only sees the
    close code 4401 after the handshake was accepted, not when it is refused.
    """
    if connection.scope["type"] == "websocket":
        return
    if not is_authenticated(connection.cookies.get(SESSION_COOKIE)):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, LOGIN_AGAIN)


# Close code of a WebSocket without a valid session cookie; the frontend then goes to the login screen
WS_UNAUTHORIZED = 4401


def websocket_authenticated(connection: HTTPConnection) -> bool:
    return is_authenticated(connection.cookies.get(SESSION_COOKIE))
