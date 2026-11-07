"""Everything for the console (#2) in one answer: `build_console_read`.

Stub from the sprint 5 foundation; track B fills it in (see the build plan, track B).
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.console import ConsoleRead

# The rank on the console: a fixed text for now
RANK = "Nieuwe wachter"


class NoLinkedDeviceError(Exception):
    """The player has no linked communicator yet: GET /console answers 409."""


async def build_console_read(db: AsyncSession, player_id: int) -> ConsoleRead:
    """Player, rank, energy, guardians, meters with values, the open quest, the last 20 messages (newest
    first) and the linked communicator. Raises NoLinkedDeviceError without a linked communicator."""
    raise NotImplementedError("build_console_read: track B")
