"""send_device_command: the service behind POST /devices/{id}/commands, also used by the backend itself
(e.g. `signal` at the first contact)."""

import pytest
from sqlalchemy import select

from app.iot import contract
from app.iot.broker import BrokerUnavailable
from app.models.device import Command
from app.services.device_commands import InvalidCommandArgsError, UnknownCommandError, send_device_command
from tests.factories import make_device


async def test_signal_is_stored_and_published(db, iot):
    device = await make_device(db, online=True)
    command = await send_device_command(db, iot, device, "signal", {"pattern": "contact", "color": "wind"})
    assert (command.name, command.status, command.args) == (
        "signal",
        "sent",
        {"pattern": "contact", "color": "wind"},
    )
    [(device_id, message)] = iot.broker.commands
    assert device_id == "comm-1"
    assert (message.id, message.name, message.v) == (command.id, contract.CMD_SIGNAL, contract.VERSION)
    assert (await db.scalars(select(Command))).one().id == command.id


async def test_args_get_the_defaults_of_the_contract(db, iot):
    device = await make_device(db)
    command = await send_device_command(db, iot, device, "blink", {})
    assert command.args == {"times": contract.BLINK_TIMES_DEFAULT}


@pytest.mark.parametrize(
    ("name", "args", "error"),
    [
        ("dance", {}, UnknownCommandError),
        ("signal", {"pattern": "contact", "color": "lavender"}, InvalidCommandArgsError),
        ("signal", {"color": "wind"}, InvalidCommandArgsError),
    ],
)
async def test_invalid_commands_are_not_stored(db, iot, name, args, error):
    device = await make_device(db)
    with pytest.raises(error):
        await send_device_command(db, iot, device, name, args)
    assert (await db.scalars(select(Command))).all() == []
    assert iot.broker.commands == []


async def test_broker_down_marks_the_command_failed_and_raises(db, iot):
    device = await make_device(db)
    iot.broker.connected = False
    with pytest.raises(BrokerUnavailable):
        await send_device_command(db, iot, device, "signal", {"pattern": "contact", "color": "fire"})
    command = (await db.scalars(select(Command))).one()
    assert (command.status, command.error) == ("failed", "broker_unavailable")
