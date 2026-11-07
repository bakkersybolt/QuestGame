"""The map for the player (#11): GET /player-map. The map itself is GET /play-area/map.svg (also for the
player).

Stub from the sprint 5 foundation (501); track B builds it. Who may: the player and the admin.
"""

from fastapi import APIRouter

from app.api.deps import DbSession, PlayerId, not_built
from app.schemas.player_map import PlayerMapRead

router = APIRouter()

MAP_NOT_READY = "De kaart is nog niet klaar"


@router.get(
    "",
    response_model=PlayerMapRead,
    summary="De plekken op de kaart van de speler",
    responses={
        409: {"description": f"{MAP_NOT_READY} (nog geen veelhoek getekend)"},
        501: {"description": "Nog niet gebouwd (sprint 5, track B)"},
    },
)
async def get_player_map(player_id: PlayerId, db: DbSession) -> PlayerMapRead:
    """The places (name, kind, distance and direction from the base; no address or coordinates), the label
    of the base and the colour of the last picture from Overzij."""
    raise not_built()
