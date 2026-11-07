"""The one player (`/player`): name and age, and starting the onboarding over (admin and tests, also e2e).

Who may: the player and the admin (`PlayerId`); starting over only the admin.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import ADMIN_ONLY, LOGIN_AGAIN, DbSession, Iot, PlayerId, require_admin
from app.iot.service import publish_mode
from app.models.player import Player
from app.schemas.player import PlayerRead, PlayerUpdate
from app.services import onboarding
from app.services.console_events import notify_console
from app.services.player import load_player, replace_name_and_age

router = APIRouter()

INVALID_PLAYER = "Naam leeg of langer dan 50 tekens, of leeftijd buiten 6-14"
GONE = {401: {"description": f"{LOGIN_AGAIN} (geen cookie, of de speler van het cookie bestaat niet meer)"}}


async def _player(db: DbSession, player_id: int) -> Player:
    """The player of the cookie; a cookie of a player that no longer exists is no login (401)."""
    player = await load_player(db, player_id)
    if player is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, LOGIN_AGAIN)
    return player


@router.get("", response_model=PlayerRead, summary="De speler", responses=GONE)
async def get_player(player_id: PlayerId, db: DbSession) -> Player:
    """The player of the cookie (the admin: the one player), with energy and buddy."""
    return await _player(db, player_id)


@router.put(
    "",
    response_model=PlayerRead,
    summary="Naam en leeftijd wijzigen",
    responses={422: {"description": INVALID_PLAYER}, **GONE},
)
async def update_player(payload: PlayerUpdate, player_id: PlayerId, db: DbSession) -> Player:
    """Replaces name and age (age may be null)."""
    player = await replace_name_and_age(db, await _player(db, player_id), payload)
    await notify_console(player.id)
    return player


@router.post(
    "/reset-onboarding",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Onboarding opnieuw starten",
    dependencies=[Depends(require_admin)],
    responses={403: {"description": ADMIN_ONLY}, **GONE},
)
async def reset_onboarding(player_id: PlayerId, db: DbSession, iot: Iot) -> None:
    """Back to the start: guardians, meters, messages and quests gone, energy 5, not onboarded; the
    communicator is unlinked and its mode becomes `unlinked` (retained). The code stays."""
    player = await _player(db, player_id)
    for device in await onboarding.reset_onboarding(db, player):
        await publish_mode(iot.broker, device)
    await notify_console(player.id)
