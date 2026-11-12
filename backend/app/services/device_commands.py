"""Sending a command to a device: check the arguments against the contract, store it, publish it on `cmd`.

Used by POST /devices/{id}/commands and by the backend itself (e.g. `signal` at the first contact, sprint 6).
The device answers with an ack; `handle_device_message` sets the status to acked or failed.
"""

import uuid
from typing import Any

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.iot import contract
from app.iot.broker import BrokerUnavailable
from app.iot.handlers import utcnow
from app.iot.service import IotService
from app.models.device import Command, Device

__all__ = ["BrokerUnavailable", "InvalidCommandArgsError", "UnknownCommandError", "send_device_command"]


class UnknownCommandError(ValueError):
    """The name is not a command of the contract (COMMAND_ARGS)."""

    def __init__(self, name: str) -> None:
        known = ", ".join(sorted(contract.COMMAND_ARGS))
        super().__init__(f"Onbekend commando '{name}' ({known})")


class InvalidCommandArgsError(ValueError):
    """The arguments do not fit the contract; `errors` are pydantic's errors (without url)."""

    def __init__(self, error: ValidationError) -> None:
        super().__init__(str(error))
        self.errors = error.errors(include_url=False)


async def send_device_command(
    db: AsyncSession, iot: IotService, device: Device, name: str, args: dict[str, Any]
) -> Command:
    """Checks `args` (completed with the defaults of the contract), stores the command (status `sent`) and
    publishes it. Commits.

    Raises UnknownCommandError or InvalidCommandArgsError before anything is stored, and BrokerUnavailable
    when the broker is down (the command is then stored as `failed` with error `broker_unavailable`).
    A device that is offline does not get it: the command stays `sent` (QoS 1, not retained), so check
    `device.online` first when that matters.
    """
    args_model = contract.COMMAND_ARGS.get(name)
    if args_model is None:
        raise UnknownCommandError(name)
    try:
        checked = args_model.model_validate(args).model_dump()
    except ValidationError as error:
        raise InvalidCommandArgsError(error) from error

    command = Command(
        id=str(uuid.uuid4()),
        device_pk=device.id,
        name=name,
        args=checked,
        status="sent",
        created_at=utcnow(),
    )
    # Stored before sending: a fast device can answer before the caller is finished
    db.add(command)
    await db.commit()
    message = contract.Command(v=contract.VERSION, id=command.id, name=command.name, args=checked)
    try:
        await iot.broker.send_command(device.device_id, message)
    except BrokerUnavailable:
        command.status, command.error = "failed", "broker_unavailable"
        await db.commit()
        raise
    await db.refresh(command)
    return command
