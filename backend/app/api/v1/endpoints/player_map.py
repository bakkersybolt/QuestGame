"""The map for the player (#11): GET /player-map. The map itself is GET /play-area/map.svg (also for the
player).

Who may: the player and the admin.
"""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, PlayerId
from app.schemas.player_map import PlayerMapRead
from app.services.play_area import NoBoundaryError
from app.services.player_map import build_player_map

router = APIRouter()

MAP_NOT_READY = "De kaart is nog niet klaar"


@router.get(
    "",
    response_model=PlayerMapRead,
    summary="De plekken op de kaart van de speler",
    responses={409: {"description": f"{MAP_NOT_READY} (nog geen veelhoek getekend)"}},
)
async def get_player_map(player_id: PlayerId, db: DbSession) -> PlayerMapRead:
    """The places (name, kind, distance and direction from the base; no address or coordinates), the label
    of the base and the colour of the last picture from Overzij."""
    try:
        return await build_player_map(db, player_id)
    except NoBoundaryError:
        raise HTTPException(status.HTTP_409_CONFLICT, MAP_NOT_READY) from None
