"""Test mode (DEBUG only, admin): a simulated communicator for playing the game without hardware.

The drawer on the console drives it. Everything it does goes over the broker like a real communicator (see
app/testmode/communicator.py). Mounted only with DEBUG on (app/api/v1/router.py).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession, Iot
from app.iot.broker import BrokerUnavailable, DynsecError
from app.models.device import Device
from app.schemas.test_mode import (
    TestModeStatus,
    TestOutingCreate,
    TestScenario,
    TestScenarioCreate,
    TestSpeedUpdate,
)
from app.services.game_settings_defs import active_settings
from app.testmode.communicator import (
    DEVICE_ID,
    TestCommunicator,
    TestModeBusy,
    TestModeNotReady,
    TestModeUnavailable,
    get_test_communicator,
    outing_step,
    scenario_list,
)

router = APIRouter()

Communicator = Annotated[TestCommunicator, Depends(get_test_communicator)]
BROKER_DOWN = "De MQTT-broker is niet bereikbaar. Draait hij? (docker compose up -d mosquitto)"


def _http_error(error: Exception) -> HTTPException:
    if isinstance(error, TestModeUnavailable):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error))
    if isinstance(error, BrokerUnavailable | DynsecError):
        return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, BROKER_DOWN)
    if isinstance(error, TestModeBusy | TestModeNotReady):
        return HTTPException(status.HTTP_409_CONFLICT, str(error))
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error))


HANDLED = (TestModeUnavailable, BrokerUnavailable, DynsecError, TestModeBusy, TestModeNotReady, ValueError)


async def _status(db: DbSession, communicator: TestCommunicator) -> TestModeStatus:
    device = await db.scalar(select(Device).where(Device.device_id == DEVICE_ID))
    return TestModeStatus(
        device_id=DEVICE_ID,
        exists=device is not None,
        login_code=device.login_code if device else None,
        linked=device is not None and device.player_id is not None,
        **communicator.status(),
    )


@router.get("", response_model=TestModeStatus, summary="Stand van de test-communicator")
async def get_status(db: DbSession, communicator: Communicator) -> TestModeStatus:
    return await _status(db, communicator)


@router.get("/scenarios", response_model=list[TestScenario], summary="Scenario's van de simulator")
async def get_scenarios() -> list[TestScenario]:
    try:
        return [TestScenario.model_validate(item) for item in scenario_list()]
    except HANDLED as error:
        raise _http_error(error) from error


@router.post("/device", response_model=TestModeStatus, summary="Test-communicator aanmaken en aanzetten")
async def prepare_device(db: DbSession, iot: Iot, communicator: Communicator) -> TestModeStatus:
    """Creates the device (or gives it a new password), a login code, and connects it to the broker."""
    try:
        await communicator.prepare(db, iot)
        communicator.connect()
    except HANDLED as error:
        raise _http_error(error) from error
    return await _status(db, communicator)


@router.post("/link", response_model=TestModeStatus, summary="Koppelen aan de speler")
async def link(db: DbSession, iot: Iot, communicator: Communicator) -> TestModeStatus:
    """Like the first player login with the code: links the communicator and starts the onboarding."""
    try:
        await communicator.link(db, iot)
    except HANDLED as error:
        raise _http_error(error) from error
    return await _status(db, communicator)


@router.post("/connect", response_model=TestModeStatus, summary="Aanzetten (online)")
async def connect(db: DbSession, communicator: Communicator) -> TestModeStatus:
    try:
        communicator.connect()
    except HANDLED as error:
        raise _http_error(error) from error
    return await _status(db, communicator)


@router.post("/disconnect", response_model=TestModeStatus, summary="Uitzetten (offline)")
async def disconnect(db: DbSession, communicator: Communicator) -> TestModeStatus:
    await communicator.disconnect()
    return await _status(db, communicator)


@router.put("/speed", response_model=TestModeStatus, summary="Snelheid van het log")
async def set_speed(payload: TestSpeedUpdate, db: DbSession, communicator: Communicator) -> TestModeStatus:
    try:
        communicator.set_speed(payload.speed)
    except HANDLED as error:
        raise _http_error(error) from error
    return await _status(db, communicator)


@router.post("/outing", response_model=TestModeStatus, summary="Een rondje buiten loggen")
async def play_outing(payload: TestOutingCreate, db: DbSession, communicator: Communicator) -> TestModeStatus:
    """An afternoon with this many minutes outside and runs; sent right away when online, else later."""
    try:
        _, game_settings = await active_settings(db)
        step = outing_step(
            payload.outdoor_minutes,
            payload.runs,
            payload.run_seconds,
            payload.place,
            game_settings.outing_close_indoor_minutes,
        )
        communicator.play((step,))
    except HANDLED as error:
        raise _http_error(error) from error
    return await _status(db, communicator)


@router.post("/scenario", response_model=TestModeStatus, summary="Een scenario van de simulator spelen")
async def play_scenario(
    payload: TestScenarioCreate, db: DbSession, communicator: Communicator
) -> TestModeStatus:
    try:
        communicator.play_scenario(payload.name, payload.step)
    except HANDLED as error:
        raise _http_error(error) from error
    return await _status(db, communicator)


@router.delete("/log", response_model=TestModeStatus, summary="Onverstuurd log weggooien")
async def clear_log(db: DbSession, communicator: Communicator) -> TestModeStatus:
    communicator.clear_log()
    return await _status(db, communicator)
