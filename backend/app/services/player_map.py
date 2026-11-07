"""The map for the player (#11): the numbered places without address or coordinates.

Uses the same numbering as GET /play-area/map.svg (`build_place_reads`): only enabled places, 1, 2, ... by
distance from the base.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.player import Player
from app.schemas.player_map import PlayerMapPlace, PlayerMapRead
from app.services.play_area import NoBoundaryError, build_place_reads, get_play_area, resolve_base

BASE_LABEL = "Jouw basis"


async def build_player_map(db: AsyncSession, player_id: int) -> PlayerMapRead:
    """The places for the player, the label of the base and the colour of Overzij (= comm_energy).

    Raises NoBoundaryError when no polygon is drawn yet.
    """
    play_area = await get_play_area(db)
    if play_area.boundary is None:
        raise NoBoundaryError
    player = await db.get(Player, player_id, populate_existing=True)
    energy = player.comm_energy if player is not None else 0
    places = [
        PlayerMapPlace(
            number=read.number,
            name=read.name,
            kind=read.kind,
            distance_m=round(read.distance_m, 1),
            direction=read.direction,
        )
        for read in build_place_reads(play_area.places, resolve_base(play_area))
        if read.number is not None
    ]
    return PlayerMapRead(base_label=BASE_LABEL, places=places, overzij_color=max(0, min(100, energy)))
