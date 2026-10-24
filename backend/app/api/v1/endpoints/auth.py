"""Login with the one app password (no accounts): sets, clears and reports the session cookie."""

from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Response, status

from app.api.deps import is_authenticated
from app.core.config import settings
from app.core.security import (
    SESSION_COOKIE,
    SESSION_MAX_AGE_S,
    check_password,
    login_throttle,
    make_session_token,
)
from app.schemas.auth import AuthStatus, LoginRequest

router = APIRouter()

WRONG_PASSWORD = "Wachtwoord onjuist"
TOO_MANY_ATTEMPTS = "Te veel pogingen, wacht een minuut"


def _secure() -> bool:
    """`Secure` everywhere except in development over plain http."""
    return not settings.DEBUG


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
    response.set_cookie(
        SESSION_COOKIE,
        make_session_token(settings.APP_PASSWORD),
        max_age=SESSION_MAX_AGE_S,
        path="/",
        httponly=True,
        samesite="lax",
        secure=_secure(),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Uitloggen")
async def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax", secure=_secure())


@router.get("/me", response_model=AuthStatus, summary="Ingelogd of niet")
async def me(
    session: Annotated[str | None, Cookie(alias=SESSION_COOKIE)] = None,
) -> AuthStatus:
    """Never 401: the frontend uses it to decide whether to show the login screen."""
    return AuthStatus(authenticated=is_authenticated(session), auth_enabled=settings.auth_enabled)
