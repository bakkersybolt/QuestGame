"""Minute values per device for #12 (sprint 6b, plak 32): `sensor_minutes`.

Interface of the foundation; track A builds it. `update_for_chunk` is called by `log_sync.store_chunk` for
every new (not duplicate) chunk, in the open transaction; it is a no-op until track A fills it in.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.services.game_settings_defs import GameSettingsValues


async def update_for_chunk(db: AsyncSession, device_pk: int, chunk: contract.LogChunk) -> None:
    """Summarises the lines of `chunk` per UTC minute and merges them into `sensor_minutes` (no commit)."""
    return None


async def rebuild(db: AsyncSession, device_pk: int | None, settings: GameSettingsValues) -> int:
    """Builds the minutes of one device (None = all) again from `log_chunks`; returns how many."""
    raise NotImplementedError("sensor_minutes.rebuild: track A")


async def rescore(db: AsyncSession, settings: GameSettingsValues) -> int:
    """Calculates `outdoor_score` of all minutes again with `settings`; returns the number of minutes."""
    raise NotImplementedError("sensor_minutes.rescore: track A")
