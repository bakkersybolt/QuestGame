"""The one player (`/player`): name and age, starting the onboarding over (admin and tests, also e2e), and
the test quest of #9 (sprint 5b).

Who may: the player and the admin (`PlayerId`); starting over and the test quest only the admin.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import ADMIN_ONLY, LOGIN_AGAIN, DbSession, Iot, PlayerId, require_admin
from app.iot.service import publish_compasses, publish_mode
from app.models.player import Player
from app.schemas.player import PlayerRead, PlayerUpdate, TestQuestCreate, TestQuestRead
from app.services import compass, onboarding
from app.services.console_events import notify_console
from app.services.game_events import publish_pending_game_events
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
    communicator is unlinked and its mode becomes `unlinked` (retained), its compass `off`. The code
    stays; the next player login creates the onboarding quest again."""
    player = await _player(db, player_id)
    linked = await compass.devices_of_player(db, player.id)
    changed = await onboarding.reset_onboarding(db, player)
    await publish_pending_game_events(db, iot.hub)
    for device in changed:
        await publish_mode(iot.broker, device)
    await publish_compasses(iot.broker, db, linked)
    await notify_console(player.id)


PLACE_GONE = "De plek bestaat niet (meer) of is verborgen"
NO_DEVICE = "Er is geen communicator gekoppeld."


@router.post(
    "/test-quest",
    response_model=TestQuestRead,
    status_code=status.HTTP_201_CREATED,
    summary="Testopdracht geven: ga naar een plek",
    dependencies=[Depends(require_admin)],
    responses={
        403: {"description": ADMIN_ONLY},
        404: {"description": PLACE_GONE},
        409: {"description": NO_DEVICE},
        422: {"description": "radius_m buiten 5-30"},
        **GONE,
    },
)
async def create_test_quest(
    payload: TestQuestCreate, player_id: PlayerId, db: DbSession, iot: Iot
) -> TestQuestRead:
    """A go_to_place quest (source `test`) to the place; an open quest is `cancelled` first (at most one is
    open). The compass of the linked communicator is published again."""
    player = await _player(db, player_id)
    try:
        quest, devices = await compass.give_test_quest(db, player, payload.place_id, payload.radius_m)
    except compass.PlaceGone as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, PLACE_GONE) from error
    except compass.NoLinkedDevice as error:
        raise HTTPException(status.HTTP_409_CONFLICT, NO_DEVICE) from error
    await publish_pending_game_events(db, iot.hub)
    await publish_compasses(iot.broker, db, devices)
    await notify_console(player.id)
    return quest


@router.delete(
    "/test-quest",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Testopdracht stoppen",
    dependencies=[Depends(require_admin)],
    responses={403: {"description": ADMIN_ONLY}, **GONE},
)
async def cancel_test_quest(player_id: PlayerId, db: DbSession, iot: Iot) -> None:
    """The open test quest becomes `cancelled` and the compass is published again; no open test quest: 204
    as well (nothing to do). Another open quest (e.g. the onboarding quest) stays open."""
    player = await _player(db, player_id)
    if await compass.stop_test_quest(db, player):
        await publish_pending_game_events(db, iot.hub)
        await publish_compasses(iot.broker, db, await compass.devices_of_player(db, player.id))
        await notify_console(player.id)
