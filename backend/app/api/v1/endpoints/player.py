"""The one player (`/player`): name and age, and starting the onboarding over (admin and tests, also e2e).

Stubs from the sprint 5 foundation (501); track A builds them. Who may: the player and the admin (`PlayerId`).
"""

from fastapi import APIRouter, status

from app.api.deps import DbSession, PlayerId, not_built
from app.schemas.player import PlayerRead, PlayerUpdate

router = APIRouter()

NOT_BUILT_A = {501: {"description": "Nog niet gebouwd (sprint 5, track A)"}}
INVALID_PLAYER = "Naam leeg of langer dan 50 tekens, of leeftijd buiten 6-14"


@router.get("", response_model=PlayerRead, summary="De speler", responses=NOT_BUILT_A)
async def get_player(player_id: PlayerId, db: DbSession) -> PlayerRead:
    """The player of the cookie (the admin: the one player), with energy and buddy."""
    raise not_built()


@router.put(
    "",
    response_model=PlayerRead,
    summary="Naam en leeftijd wijzigen",
    responses={422: {"description": INVALID_PLAYER}, **NOT_BUILT_A},
)
async def update_player(payload: PlayerUpdate, player_id: PlayerId, db: DbSession) -> PlayerRead:
    """Replaces name and age (age may be null)."""
    raise not_built()


@router.post(
    "/reset-onboarding",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Onboarding opnieuw starten",
    responses=NOT_BUILT_A,
)
async def reset_onboarding(player_id: PlayerId, db: DbSession) -> None:
    """Back to the start: guardians, meters, messages and quests gone, energy 5, not onboarded; the
    communicator is unlinked and its mode becomes `unlinked` (retained). The code stays."""
    raise not_built()
