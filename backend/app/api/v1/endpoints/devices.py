"""Devices: register (with their own broker account), follow live and send commands."""

import re
import secrets
import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from pydantic import ValidationError
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import ADMIN_ONLY, LOGIN_AGAIN, WS_UNAUTHORIZED, DbSession, Iot, websocket_admin
from app.core.config import settings
from app.iot import contract, dynsec
from app.iot.broker import BrokerUnavailable, DynsecError
from app.iot.handlers import utcnow
from app.iot.service import IotService, publish_compass, publish_mode
from app.models.device import Command, Device, Telemetry
from app.schemas.device import (
    CommandCreate,
    CommandRead,
    CompassUpdate,
    DeviceCreate,
    DeviceCreated,
    DeviceCredentials,
    DeviceRead,
    LoginCodeUpdate,
    MessageRead,
    TelemetryRead,
)
from app.services import onboarding
from app.services.compass import device_read
from app.services.console_events import notify_console

router = APIRouter()
# The contract for the frontend (which commands exist and their arguments), under /api/v1/contract
contract_router = APIRouter()


BROKER_DOWN = "De MQTT-broker is niet bereikbaar. Draait hij? (docker compose up -d mosquitto)"


def _slug(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:28].strip("-")
    return slug if len(slug) >= 2 else "apparaat"


async def _get_device(db: DbSession, device_id: str) -> Device:
    device = await db.scalar(select(Device).where(Device.device_id == device_id))
    if device is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Apparaat '{device_id}' bestaat niet")
    return device


async def _broker_call(iot: IotService, commands: dynsec.Commands, ignore_errors: bool = False) -> None:
    try:
        await iot.broker.dynsec(commands, ignore_errors=ignore_errors)
    except BrokerUnavailable as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, BROKER_DOWN) from error
    except DynsecError as error:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY, f"De broker weigerde de wijziging: {error}"
        ) from error


def _credentials(device_id: str, password: str) -> DeviceCredentials:
    return DeviceCredentials(
        device_id=device_id,
        mqtt_username=device_id,
        mqtt_password=password,
        mqtt_uri=settings.MQTT_PUBLIC_URI,
    )


@contract_router.get("", summary="Contract: commando's en hun argumenten")
async def get_contract():
    """The frontend builds its command buttons from this, so a new command needs no frontend change."""
    return {
        "version": contract.VERSION,
        "commands": {name: model.model_json_schema() for name, model in contract.COMMAND_ARGS.items()},
    }


@router.websocket("/stream")
async def stream(websocket: WebSocket, iot: Iot) -> None:
    """Live events of all devices: telemetry, status, info, log and ack (see contract/messages.json).

    Without a valid session cookie: accepted and closed at once with 4401 (the browser sees that code); a
    player gets 4403 (admin only).
    """
    await websocket.accept()
    refused = websocket_admin(websocket)
    if refused is not None:
        await websocket.close(code=refused, reason=LOGIN_AGAIN if refused == WS_UNAUTHORIZED else ADMIN_ONLY)
        return
    async with iot.hub.subscribe() as queue:
        try:
            await websocket.send_json({"type": "hello", "broker_connected": iot.broker.connected})
            while True:
                await websocket.send_json(await queue.get())
        except WebSocketDisconnect:
            pass


@router.get("", response_model=list[DeviceRead], summary="Alle apparaten")
async def list_devices(db: DbSession) -> list[DeviceRead]:
    devices = (await db.scalars(select(Device).order_by(Device.name))).all()
    return [await device_read(db, device) for device in devices]


@router.post(
    "", response_model=DeviceCreated, status_code=status.HTTP_201_CREATED, summary="Apparaat aanmaken"
)
async def create_device(payload: DeviceCreate, db: DbSession, iot: Iot):
    """Creates the device and its broker account, and publishes its mode (`unlinked`, retained). The password
    is in the answer, only this once."""
    device_id = payload.device_id
    if device_id is None:
        base = _slug(payload.name)
        device_id, n = base, 2
        while await db.scalar(select(Device.id).where(Device.device_id == device_id)):
            device_id, n = f"{base}-{n}", n + 1
    elif await db.scalar(select(Device.id).where(Device.device_id == device_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, f"Apparaat '{device_id}' bestaat al")

    password = secrets.token_urlsafe(24)
    # Leftovers of an earlier attempt are removed first, so creating is safe to repeat
    await _broker_call(iot, dynsec.delete_device(device_id), ignore_errors=True)
    await _broker_call(iot, dynsec.create_device(device_id, password))

    device = Device(device_id=device_id, name=payload.name, created_at=utcnow())
    db.add(device)
    await db.commit()
    await db.refresh(device)
    # A new device starts `unlinked`; this also replaces a retained mode (and compass) of an earlier device
    # with this id
    await publish_mode(iot.broker, device)
    await publish_compass(iot.broker, db, device)
    return DeviceCreated(
        **(await device_read(db, device)).model_dump(),
        credentials=_credentials(device_id, password),
    )


@router.get("/{device_id}", response_model=DeviceRead, summary="Eén apparaat")
async def get_device(device_id: str, db: DbSession) -> DeviceRead:
    return await device_read(db, await _get_device(db, device_id))


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Apparaat verwijderen")
async def delete_device(device_id: str, db: DbSession, iot: Iot):
    """Removes the device, its measurements and commands, and its broker account."""
    device = await _get_device(db, device_id)
    await _broker_call(iot, dynsec.delete_device(device_id), ignore_errors=True)
    await db.execute(delete(Telemetry).where(Telemetry.device_pk == device.id))
    await db.execute(delete(Command).where(Command.device_pk == device.id))
    await db.delete(device)
    await db.commit()
    iot.journal.clear(device_id)


CODE_IN_USE = "Deze code is al in gebruik"


@router.put(
    "/{device_id}/login-code",
    response_model=DeviceRead,
    summary="De code van 4 cijfers kiezen, wijzigen of wissen",
    responses={
        404: {"description": "Apparaat niet gevonden"},
        409: {"description": f"{CODE_IN_USE} (bij een ander apparaat)"},
        422: {"description": "Niet precies 4 cijfers"},
    },
)
async def set_login_code(device_id: str, payload: LoginCodeUpdate, db: DbSession) -> DeviceRead:
    """`{"login_code": "3751"}` sets the code (unique over devices); `null` clears it. The link with the
    player stays: a new code only matters for the next login."""
    device = await _get_device(db, device_id)
    code = payload.login_code
    if code is not None and await db.scalar(
        select(Device.id).where(Device.login_code == code, Device.id != device.id)
    ):
        raise HTTPException(status.HTTP_409_CONFLICT, CODE_IN_USE)
    device.login_code = code
    try:
        await db.commit()
    except IntegrityError as error:  # another request took the code in the meantime
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, CODE_IN_USE) from error
    await db.refresh(device)
    return await device_read(db, device)


@router.put(
    "/{device_id}/compass",
    response_model=DeviceRead,
    summary="Kompasstand van de led-ring kiezen",
    responses={
        404: {"description": "Apparaat niet gevonden"},
        422: {"description": "mode is niet off, north of quest"},
    },
)
async def set_compass(device_id: str, payload: CompassUpdate, db: DbSession, iot: Iot) -> DeviceRead:
    """`{"mode": "quest"}` points the ring to the place of the open quest of the player, `north` to the
    north, `off` makes it the head again. Saves `devices.compass_mode` and publishes the compass
    (retained)."""
    device = await _get_device(db, device_id)
    device.compass_mode = payload.mode
    await db.commit()
    await db.refresh(device)
    await publish_compass(iot.broker, db, device)
    return await device_read(db, device)


@router.post(
    "/{device_id}/unlink",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Koppeling met de speler losmaken",
    responses={404: {"description": "Apparaat niet gevonden"}},
)
async def unlink_device(device_id: str, db: DbSession, iot: Iot) -> None:
    """Unlinks the communicator; its mode becomes `unlinked` (retained). Not linked: 204 as well.

    The data of the player (guardians, energy, ...) stay; to start over use POST /player/reset-onboarding.
    """
    device = await _get_device(db, device_id)
    player_id = device.player_id
    if await onboarding.unlink_device(db, device):
        await publish_mode(iot.broker, device)
    if player_id is not None:
        # Unlinked, the compass no longer follows the quest of the player
        await publish_compass(iot.broker, db, device)
        await notify_console(player_id)


@router.post("/{device_id}/credentials", response_model=DeviceCredentials, summary="Nieuw wachtwoord")
async def rotate_credentials(device_id: str, db: DbSession, iot: Iot):
    """A new broker password; the old one stops working at once. Provision the device again afterwards."""
    await _get_device(db, device_id)
    password = secrets.token_urlsafe(24)
    await _broker_call(iot, dynsec.set_password(device_id, password))
    return _credentials(device_id, password)


@router.get("/{device_id}/telemetry", response_model=list[TelemetryRead], summary="Laatste metingen")
async def list_telemetry(device_id: str, db: DbSession, limit: Annotated[int, Query(ge=1, le=500)] = 50):
    device = await _get_device(db, device_id)
    rows = await db.scalars(
        select(Telemetry)
        .where(Telemetry.device_pk == device.id)
        .order_by(Telemetry.received_at.desc(), Telemetry.id.desc())
        .limit(limit)
    )
    return rows.all()


@router.get("/{device_id}/messages", response_model=list[MessageRead], summary="Ruwe berichten (debug)")
async def list_messages(
    device_id: str,
    db: DbSession,
    iot: Iot,
    limit: Annotated[int, Query(ge=1, le=2000)] = 500,
    kind: str | None = None,
    direction: Literal["in", "out"] | None = None,
):
    """The last raw MQTT messages to and from the device, newest first (in memory: empty after a restart)."""
    await _get_device(db, device_id)
    return iot.journal.entries(device_id, limit=limit, kind=kind, direction=direction)


@router.get("/{device_id}/commands", response_model=list[CommandRead], summary="Laatste commando's")
async def list_commands(device_id: str, db: DbSession, limit: Annotated[int, Query(ge=1, le=100)] = 20):
    device = await _get_device(db, device_id)
    rows = await db.scalars(
        select(Command).where(Command.device_pk == device.id).order_by(Command.created_at.desc()).limit(limit)
    )
    return rows.all()


@router.post(
    "/{device_id}/commands",
    response_model=CommandRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Commando sturen",
)
async def send_command(device_id: str, payload: CommandCreate, db: DbSession, iot: Iot):
    """Sends a command; the device confirms with an ack (status becomes acked or failed, live via /stream)."""
    device = await _get_device(db, device_id)
    args_model = contract.COMMAND_ARGS.get(payload.name)
    if args_model is None:
        known = ", ".join(sorted(contract.COMMAND_ARGS))
        raise HTTPException(422, f"Onbekend commando '{payload.name}' ({known})")
    try:
        args = args_model.model_validate(payload.args).model_dump()
    except ValidationError as error:
        raise HTTPException(422, error.errors(include_url=False)) from error

    command = Command(
        id=str(uuid.uuid4()),
        device_pk=device.id,
        name=payload.name,
        args=args,
        status="sent",
        created_at=utcnow(),
    )
    # Stored before sending: a fast device can answer before this request is finished
    db.add(command)
    await db.commit()
    message = contract.Command(v=contract.VERSION, id=command.id, name=command.name, args=args)
    try:
        await iot.broker.send_command(device_id, message)
    except BrokerUnavailable as error:
        command.status, command.error = "failed", "broker_unavailable"
        await db.commit()
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, BROKER_DOWN) from error
    await db.refresh(command)
    return command
