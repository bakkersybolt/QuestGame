"""#12 Metingen, tab Instellingen (sprint 6b, plak 34-35; admin only): the game settings in versions.

Stubs of the foundation (501); track C builds them in app/services/game_settings.py. Error codes: build plan
sprint 6b, foutcodetabel (a value out of range or an unknown key: 422 per key from the schema).
"""

from fastapi import APIRouter, status

from app.api.deps import ADMIN_ONLY, DbSession, Iot, not_built
from app.schemas.game_settings import (
    GameSettingsPreviewRead,
    GameSettingsPreviewRequest,
    GameSettingsRead,
    GameSettingsSaved,
    GameSettingsUpdate,
    GameSettingsVersionRead,
)

router = APIRouter()

VERSION_GONE = "Deze versie bestaat niet."
ADMIN_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_403_FORBIDDEN: {"description": ADMIN_ONLY},
    status.HTTP_501_NOT_IMPLEMENTED: {"description": "Nog niet gebouwd"},
}


@router.get(
    "", response_model=GameSettingsRead, summary="De actieve spelinstellingen", responses=ADMIN_RESPONSES
)
async def read_game_settings(db: DbSession) -> GameSettingsRead:
    """The active version with per setting its value, default, range, unit and group."""
    raise not_built()


@router.get(
    "/versions",
    response_model=list[GameSettingsVersionRead],
    summary="Alle versies",
    responses=ADMIN_RESPONSES,
)
async def list_game_settings_versions(db: DbSession) -> list[GameSettingsVersionRead]:
    """All versions, newest first, with note and the changes compared with the version before."""
    raise not_built()


@router.post(
    "/preview",
    response_model=GameSettingsPreviewRead,
    summary="Proefberekening",
    responses=ADMIN_RESPONSES,
)
async def preview_game_settings(
    payload: GameSettingsPreviewRequest, db: DbSession
) -> GameSettingsPreviewRead:
    """All (or the chosen) outings calculated again with `values`, old against new; nothing is stored."""
    raise not_built()


@router.put(
    "", response_model=GameSettingsSaved, summary="Opslaan als nieuwe versie", responses=ADMIN_RESPONSES
)
async def save_game_settings(payload: GameSettingsUpdate, db: DbSession, iot: Iot) -> GameSettingsSaved:
    """A new active version; with `recalculate: all` every closed outing again (not the energy or quests)."""
    raise not_built()


@router.post(
    "/versions/{version}/restore",
    response_model=GameSettingsSaved,
    summary="Een versie terugzetten",
    responses={**ADMIN_RESPONSES, status.HTTP_404_NOT_FOUND: {"description": VERSION_GONE}},
)
async def restore_game_settings_version(version: int, db: DbSession) -> GameSettingsSaved:
    """The values of an old version as a new active version."""
    raise not_built()
