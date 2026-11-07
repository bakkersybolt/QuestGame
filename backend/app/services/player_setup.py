"""Startup: there is always exactly one player (as with the play area). Created when it is missing."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.player import DEFAULT_PLAYER_NAME, START_COMM_ENERGY, Player


async def get_player(session: AsyncSession) -> Player | None:
    """The one player (the lowest id), or None before the first startup."""
    return await session.scalar(select(Player).order_by(Player.id).limit(1))


async def ensure_player(session: AsyncSession) -> Player:
    """The player; created (name "Speler", energy 5, not onboarded) if there is none yet."""
    player = await get_player(session)
    if player is None:
        player = Player(name=DEFAULT_PLAYER_NAME, comm_energy=START_COMM_ENERGY)
        session.add(player)
        await session.commit()
        await session.refresh(player)
    return player
