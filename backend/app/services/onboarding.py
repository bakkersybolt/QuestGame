"""Linking a communicator to the player (first player login) and starting the onboarding over.

Stub from the sprint 5 foundation; track A fills it in (see "Koppelen" and "Reset onboarding" in the build
plan). These functions commit; the caller then publishes the mode (`app.iot.service.publish_mode`) and calls
`notify_console`.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.models.player import Player


async def link_device(db: AsyncSession, device: Device, player: Player) -> None:
    """In one transaction: device.player_id, onboarded_at and buddy_element, comm_energy 5, four guardians,
    nine meters, the first quest, the message of the communicator, and device.mode = low_energy."""
    raise NotImplementedError("link_device: track A")


async def reset_onboarding(db: AsyncSession, player: Player) -> list[Device]:
    """Removes guardians, meters, messages and quests, sets comm_energy 5 and onboarded_at None, unlinks the
    communicator(s) and sets their mode to unlinked (the code stays). Returns the devices whose mode changed,
    for `publish_mode`."""
    raise NotImplementedError("reset_onboarding: track A")
