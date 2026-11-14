"""The first contact (sprint 6, stroom D step 5): once `comm_energy` goes from below FIRST_CONTACT_ENERGY to
at least that value, the buddy makes contact, once per player.

`write_first_contact` adds the rows in the open transaction (the caller commits): `revealed_at` of the buddy
(who stays `offline`: the "online flash" is an animation on #2), the half message `onboarding_first_contact`
(clarity 45) and the noisy video message. After the commit `send_contact_signal` sends the command `signal`
(`{"pattern": "contact", "color": <buddy>}`) to the linked communicator(s). A communicator that is offline or
a broker that is down only gives a warning in the log: the evaluation goes on and nothing is sent again later.
"""

import logging
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.iot.broker import BrokerUnavailable
from app.models.device import Device
from app.models.game_event import GameEventKind
from app.models.guardian import Guardian, GuardianElement
from app.models.message import Message, MessageKind
from app.models.player import Player
from app.services.console import GUARDIAN_NAMES
from app.services.game_events import record_game_event
from app.services.quest_catalog import (
    FIRST_CONTACT_CLARITY,
    FIRST_CONTACT_ENERGY,
    FIRST_CONTACT_TEMPLATE,
    FIRST_CONTACT_TEXT,
    FIRST_CONTACT_VIDEO_CLARITY,
    FIRST_CONTACT_VIDEO_TEMPLATE,
    first_contact_video_text,
)

if TYPE_CHECKING:
    # app.iot.service (also behind device_commands) imports app.iot.handlers, which reaches this module
    # through the log sync and the evaluation: a module-level import would be circular
    from app.iot.service import IotService

logger = logging.getLogger(__name__)

SIGNAL_PATTERN_CONTACT = "contact"


def crosses_first_contact(
    energy_before: int, energy_after: int, threshold: int = FIRST_CONTACT_ENERGY
) -> bool:
    """True when the energy goes from below `threshold` (the game setting `first_contact_energy`) to at
    least that value."""
    return energy_before < threshold <= energy_after


async def has_had_first_contact(db: AsyncSession, player_id: int) -> bool:
    """True once the message `onboarding_first_contact` exists (unique per player)."""
    found = await db.scalar(
        select(Message.id).where(
            Message.player_id == player_id, Message.template_key == FIRST_CONTACT_TEMPLATE
        )
    )
    return found is not None


async def write_first_contact(db: AsyncSession, player: Player, now: datetime) -> bool:
    """Reveals the buddy and adds the half message and the video message (no commit). Returns False and
    changes nothing when the first contact already happened or the player has no buddy."""
    if player.buddy_element is None:
        logger.warning("Eerste contact van speler %s overgeslagen: geen maatje", player.id)
        return False
    if await has_had_first_contact(db, player.id):
        return False
    element = GuardianElement(player.buddy_element)
    guardian = await db.scalar(
        select(Guardian).where(Guardian.player_id == player.id, Guardian.element == element)
    )
    if guardian is not None and guardian.revealed_at is None:
        guardian.revealed_at = now
        await record_game_event(
            db,
            player.id,
            GameEventKind.GUARDIAN_REVEALED,
            occurred_at=now,
            detail={"guardian": element.value},
        )
    # The video first, so the half message is the newest on #2 (same created_at: the id decides)
    video = Message(
        player_id=player.id,
        guardian_element=element,
        kind=MessageKind.VIDEO,
        template_key=FIRST_CONTACT_VIDEO_TEMPLATE,
        text=first_contact_video_text(GUARDIAN_NAMES[element]),
        clarity=FIRST_CONTACT_VIDEO_CLARITY,
        created_at=now,
    )
    db.add(video)
    await db.flush()
    text = Message(
        player_id=player.id,
        guardian_element=element,
        kind=MessageKind.TEXT,
        template_key=FIRST_CONTACT_TEMPLATE,
        text=FIRST_CONTACT_TEXT,
        clarity=FIRST_CONTACT_CLARITY,
        created_at=now,
    )
    db.add(text)
    await db.flush()
    for message in (video, text):
        await record_game_event(
            db,
            player.id,
            GameEventKind.MESSAGE_RECEIVED,
            occurred_at=now,
            message_id=message.id,
            detail={"template_key": message.template_key, "guardian": element.value},
        )
    return True


async def send_contact_signal(db: AsyncSession, iot: "IotService", player: Player) -> int:
    """Sends `signal` `contact` in the colour of the buddy to every linked communicator that is online, after
    the commit. Never raises for an offline device or a broker that is down (a warning in the log); returns
    how many commands went out."""
    # Imported here: see the TYPE_CHECKING import at the top (circular through app.iot.handlers)
    from app.services.device_commands import send_device_command

    if player.buddy_element is None:
        return 0
    args = {"pattern": SIGNAL_PATTERN_CONTACT, "color": GuardianElement(player.buddy_element).value}
    devices = (
        await db.scalars(select(Device).where(Device.player_id == player.id).order_by(Device.device_id))
    ).all()
    sent = 0
    for device in devices:
        if not device.online:
            logger.warning("Signaal 'contact' niet verstuurd: '%s' is offline", device.device_id)
            continue
        try:
            await send_device_command(db, iot, device, contract.CMD_SIGNAL, args)
        except BrokerUnavailable as error:
            logger.warning("Signaal 'contact' naar '%s' niet verstuurd: %s", device.device_id, error)
            continue
        except Exception:  # the signal is a flourish: it must never break the evaluation
            logger.exception("Signaal 'contact' naar '%s' mislukt", device.device_id)
            continue
        sent += 1
    return sent
