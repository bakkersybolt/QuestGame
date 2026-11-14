"""#12 Metingen, tab Instellingen (sprint 6b, plak 34-35; admin only): the game settings in versions.

The logic is in app/services/game_settings.py. Error codes: build plan sprint 6b, foutcodetabel (a value out
of range or an unknown key: 422 per key from the schema).
"""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import ADMIN_ONLY, DbSession, Iot
from app.schemas.game_settings import (
    GameSettingsPreviewRead,
    GameSettingsPreviewRequest,
    GameSettingsRead,
    GameSettingsSaved,
    GameSettingsUpdate,
    GameSettingsVersionRead,
    chosen_values,
)
from app.services import game_settings

router = APIRouter()

VERSION_GONE = "Deze versie bestaat niet."
ADMIN_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_403_FORBIDDEN: {"description": ADMIN_ONLY},
}


@router.get(
    "", response_model=GameSettingsRead, summary="De actieve spelinstellingen", responses=ADMIN_RESPONSES
)
async def read_game_settings(db: DbSession) -> GameSettingsRead:
    """The active version with per setting its value, default, range, unit and group."""
    return await game_settings.read_settings(db)


@router.get(
    "/versions",
    response_model=list[GameSettingsVersionRead],
    summary="Alle versies",
    responses=ADMIN_RESPONSES,
)
async def list_game_settings_versions(db: DbSession) -> list[GameSettingsVersionRead]:
    """All versions, newest first, with note and the changes compared with the version before."""
    return await game_settings.list_versions(db)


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
    return await game_settings.preview(db, chosen_values(payload.values), payload.from_, payload.to)


@router.put(
    "", response_model=GameSettingsSaved, summary="Opslaan als nieuwe versie", responses=ADMIN_RESPONSES
)
async def save_game_settings(payload: GameSettingsUpdate, db: DbSession, iot: Iot) -> GameSettingsSaved:
    """A new active version; with `recalculate: all` every closed outing again (not the energy or quests)."""
    return await game_settings.save(
        db, iot, chosen_values(payload.values), payload.note, payload.recalculate
    )


@router.post(
    "/versions/{version}/restore",
    response_model=GameSettingsSaved,
    summary="Een versie terugzetten",
    responses={**ADMIN_RESPONSES, status.HTTP_404_NOT_FOUND: {"description": VERSION_GONE}},
)
async def restore_game_settings_version(version: int, db: DbSession) -> GameSettingsSaved:
    """The values of an old version as a new active version."""
    try:
        return await game_settings.restore(db, version)
    except game_settings.VersionNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, VERSION_GONE) from None
