"""The player of a request, and the player login with the code of a communicator (stroom D, step 3)."""

import hmac
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import player_login_throttle
from app.models.device import Device
from app.models.player import Player
from app.schemas.player import PlayerUpdate
from app.services.onboarding import link_device
from app.services.player_setup import ensure_player


class UnknownCommunicator(LookupError):
    """No device with this device_id (404)."""


class TooManyCodes(RuntimeError):
    """Too many wrong codes for this communicator within a minute (429)."""


class WrongCode(ValueError):
    """The code does not match, or the communicator has no code yet (401)."""


@dataclass(frozen=True)
class PlayerLogin:
    player: Player
    device: Device
    # True when this login linked the communicator (publish its mode and notify the console then)
    linked: bool


def code_matches(given: str, login_code: str | None) -> bool:
    """Constant-time comparison; a device without a code never matches."""
    return login_code is not None and hmac.compare_digest(given.encode(), login_code.encode())


async def player_login(db: AsyncSession, device_id: str, code: str) -> PlayerLogin:
    """Checks the code of the communicator (brake per communicator) and links it at the first success.

    A communicator that is already linked gives its player without linking again.
    """
    device = await db.scalar(select(Device).where(Device.device_id == device_id))
    if device is None:
        raise UnknownCommunicator(device_id)
    if player_login_throttle.blocked(device.device_id):
        raise TooManyCodes(device_id)
    if not code_matches(code, device.login_code):
        player_login_throttle.record_failure(device.device_id)
        raise WrongCode(device_id)
    if device.player_id is not None:
        player = await db.get(Player, device.player_id)
        if player is not None:
            return PlayerLogin(player=player, device=device, linked=False)
    player = await ensure_player(db)
    await link_device(db, device, player)
    await db.refresh(player)
    return PlayerLogin(player=player, device=device, linked=True)


async def load_player(db: AsyncSession, player_id: int) -> Player | None:
    return await db.get(Player, player_id)


async def replace_name_and_age(db: AsyncSession, player: Player, payload: PlayerUpdate) -> Player:
    """Replaces name and age (age may be None)."""
    player.name = payload.name
    player.age = payload.age
    await db.commit()
    await db.refresh(player)
    return player
