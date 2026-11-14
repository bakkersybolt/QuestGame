"""Login as admin (the one app password) or as player (the code of a communicator): sets, clears and reports
the session cookie with its role."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status

from app.api.deps import DbSession, session_from_cookie
from app.core.config import settings
from app.core.security import (
    SESSION_COOKIE,
    SESSION_MAX_AGE_S,
    Role,
    check_password,
    login_throttle,
    make_session_token,
)
from app.iot.service import IotService, get_iot, publish_compass, publish_mode
from app.schemas.auth import AuthStatus, LoginRequest
from app.schemas.player import PlayerLoginRequest
from app.services.console_events import notify_console
from app.services.game_events import publish_pending_game_events
from app.services.player import TooManyCodes, UnknownCommunicator, WrongCode
from app.services.player import player_login as check_player_login

router = APIRouter()

WRONG_PASSWORD = "Wachtwoord onjuist"
TOO_MANY_ATTEMPTS = "Te veel pogingen, wacht een minuut"
# Player login (error code table, sprint 5 build plan)
UNKNOWN_COMMUNICATOR = "Deze communicator kennen we niet. Vraag het aan wie je communicator bewaart."
WRONG_CODE = "Code onjuist"
TOO_MANY_CODES = "Wacht even en probeer het opnieuw"


def _secure() -> bool:
    """`Secure` everywhere except in development over plain http."""
    return not settings.DEBUG


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=SESSION_MAX_AGE_S,
        path="/",
        httponly=True,
        samesite="lax",
        secure=_secure(),
    )


@router.post(
    "/login",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Inloggen",
    responses={
        401: {"description": WRONG_PASSWORD},
        429: {"description": TOO_MANY_ATTEMPTS},
    },
)
async def login(payload: LoginRequest, response: Response) -> None:
    """Checks the password and sets the session cookie (30 days). With login off: 204 without a cookie."""
    if not settings.auth_enabled:
        return
    if login_throttle.blocked():
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TOO_MANY_ATTEMPTS)
    if not check_password(payload.password, settings.APP_PASSWORD):
        login_throttle.record_failure()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, WRONG_PASSWORD)
    _set_session_cookie(response, make_session_token(settings.APP_PASSWORD))


@router.post(
    "/player-login",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Inloggen als speler met de code van de communicator",
    responses={
        401: {"description": f"{WRONG_CODE}, of de communicator heeft nog geen code (vakjes schudden)"},
        404: {"description": UNKNOWN_COMMUNICATOR},
        422: {"description": "De code is niet precies 4 cijfers"},
        429: {"description": f"{TOO_MANY_CODES} (10 foute codes per minuut per communicator)"},
    },
)
async def player_login(
    payload: PlayerLoginRequest,
    response: Response,
    db: DbSession,
    iot: Annotated[IotService, Depends(get_iot)],
) -> None:
    """Checks the code of the communicator and sets a player cookie (30 days). The first successful login
    links the communicator to the player (stroom D, step 3); a second login only gives a new cookie.

    Also with login off (local development): the cookie makes you the player, logging out the admin again.
    """
    try:
        login = await check_player_login(db, payload.device_id, payload.code)
    except UnknownCommunicator as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, UNKNOWN_COMMUNICATOR) from error
    except TooManyCodes as error:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, TOO_MANY_CODES) from error
    except WrongCode as error:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, WRONG_CODE) from error
    if login.linked:
        await publish_pending_game_events(db, iot.hub)
        # The communicator speaks itself when its mode changes: no play_phrase from here
        await publish_mode(iot.broker, login.device)
        # An open quest with a place (e.g. a test quest from before an unlink) points the compass again
        await publish_compass(iot.broker, db, login.device)
        await notify_console(login.player.id)
    _set_session_cookie(response, make_session_token(settings.APP_PASSWORD, Role.PLAYER, login.player.id))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Uitloggen")
async def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax", secure=_secure())


@router.get("/me", response_model=AuthStatus, summary="Ingelogd of niet")
async def me(
    session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> AuthStatus:
    """Never 401: the frontend uses it to decide whether to show the login screen, and which screens (role).

    With login off a request without a cookie is the admin; with a player cookie the player."""
    current = session_from_cookie(session)
    return AuthStatus(
        authenticated=current is not None,
        auth_enabled=settings.auth_enabled,
        role=current.role if current else None,
    )
