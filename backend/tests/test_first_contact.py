"""The first contact (`app/services/first_contact.py`): once per player, and the `signal` to the communicator
(offline or a broker that is down only gives a warning)."""

import logging
from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.iot import contract
from app.models.device import Command
from app.models.guardian import Guardian, GuardianElement
from app.models.message import Message
from app.services.first_contact import crosses_first_contact, send_contact_signal, write_first_contact
from app.services.quest_catalog import (
    FIRST_CONTACT_TEMPLATE,
    FIRST_CONTACT_TEXT,
    FIRST_CONTACT_VIDEO_TEMPLATE,
)
from tests.factories import make_device, make_linked_player

NOW = datetime(2026, 11, 7, 16, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("before", "after", "crosses"),
    [(5, 35, True), (34, 35, True), (25, 60, True), (5, 34, False), (35, 60, False), (40, 100, False)],
)
def test_crosses_first_contact(before, after, crosses):
    assert crosses_first_contact(before, after) is crosses


async def test_write_first_contact_reveals_the_buddy_once(db):
    player, _ = await make_linked_player(db, buddy=GuardianElement.ICE)
    assert await write_first_contact(db, player, NOW) is True
    await db.commit()
    assert await write_first_contact(db, player, NOW) is False
    await db.commit()

    ice = await db.scalar(select(Guardian).where(Guardian.element == GuardianElement.ICE))
    assert ice.revealed_at is not None
    assert ice.status == "offline"
    others = (await db.scalars(select(Guardian).where(Guardian.element != GuardianElement.ICE))).all()
    assert all(g.revealed_at is None for g in others)
    messages = (await db.scalars(select(Message).where(Message.guardian_element == "ice"))).all()
    assert sorted(m.template_key for m in messages) == sorted(
        [FIRST_CONTACT_TEMPLATE, FIRST_CONTACT_VIDEO_TEMPLATE]
    )
    text = next(m for m in messages if m.template_key == FIRST_CONTACT_TEMPLATE)
    assert (text.text, text.clarity) == (FIRST_CONTACT_TEXT, 45)
    video = next(m for m in messages if m.template_key == FIRST_CONTACT_VIDEO_TEMPLATE)
    assert video.text == "Beeldoproep van Ysa… verbinding verbroken"


async def test_without_a_buddy_there_is_no_first_contact(db, caplog):
    player, _ = await make_linked_player(db)
    player.buddy_element = None
    await db.commit()
    with caplog.at_level(logging.WARNING):
        assert await write_first_contact(db, player, NOW) is False
    assert (
        await db.scalars(select(Message).where(Message.template_key == FIRST_CONTACT_TEMPLATE))
    ).all() == []


async def test_signal_goes_to_every_linked_communicator_that_is_online(db, iot):
    player, _ = await make_linked_player(db)
    await make_device(db, "comm-2", player_id=player.id, online=True)
    await make_device(db, "comm-3", player_id=player.id, online=False)
    await make_device(db, "other", online=True)

    assert await send_contact_signal(db, iot, player) == 2
    sent = [(device_id, cmd.name, cmd.args) for device_id, cmd in iot.broker.commands]
    assert sent == [
        ("comm-1", contract.CMD_SIGNAL, {"pattern": "contact", "color": "wind"}),
        ("comm-2", contract.CMD_SIGNAL, {"pattern": "contact", "color": "wind"}),
    ]
    stored = (await db.scalars(select(Command).order_by(Command.created_at))).all()
    assert {c.status for c in stored} == {"sent"}


async def test_signal_with_the_broker_down_is_only_a_warning(db, iot, caplog):
    player, _ = await make_linked_player(db)
    iot.broker.connected = False
    with caplog.at_level(logging.WARNING):
        assert await send_contact_signal(db, iot, player) == 0
    assert "niet verstuurd" in caplog.text
    command = await db.scalar(select(Command))
    assert (command.status, command.error) == ("failed", "broker_unavailable")


async def test_signal_to_an_offline_communicator_is_not_sent(db, iot, caplog):
    player, device = await make_linked_player(db)
    device.online = False
    await db.commit()
    with caplog.at_level(logging.WARNING):
        assert await send_contact_signal(db, iot, player) == 0
    assert iot.broker.commands == []
    assert await db.scalar(select(Command)) is None
    assert "'comm-1' is offline" in caplog.text
