"""The test communicator: one simulated device that runs inside the backend process (test mode, DEBUG only).

It is the simulator of `tools/simulate_device.py` (the same `Simulator` class, so it acts like the firmware:
mode, compass, commands with an ack, the continuous log with a window and acks), connected to the broker with
its own device account, exactly like a real communicator. The backend therefore processes its messages through
the normal chain (broker -> handlers -> log_sync -> console), which is the point of the test mode.

The simulator lives in `tools/`, which only exists in the repository (not in the production image); the test
mode is only mounted with DEBUG on (app/api/v1/router.py), and answers 503 when `tools/` is missing.

Like the real device, the simulator keeps logging while it is offline: an outing played while disconnected is
stored and uploaded at the next connect (the console then goes from `waiting` to `receiving`).
"""

import asyncio
import contextlib
import logging
import secrets
import ssl
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import ModuleType
from typing import Any

import aiomqtt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.iot import contract, dynsec
from app.iot.service import IotService, publish_compass, publish_mode
from app.models.device import Device
from app.services.console_events import notify_console
from app.services.game_events import publish_pending_game_events
from app.services.game_settings_defs import DEFAULT_SETTINGS
from app.services.onboarding import link_device
from app.services.player_setup import ensure_player

logger = logging.getLogger(__name__)

DEVICE_ID = "test-communicator"
DEVICE_NAME = "Test-communicator"
TELEMETRY_INTERVAL_S = 10.0
RECONNECT_S = 3.0
TOOLS_DIR = Path(__file__).resolve().parents[3] / "tools"

# Limits of a self-made outing (the drawer's form)
MAX_OUTDOOR_MINUTES = 120
MAX_RUN_SECONDS = 120


class TestModeUnavailable(RuntimeError):
    """tools/ (the simulator) is not there, e.g. in a production image."""


class TestModeBusy(RuntimeError):
    """An outing or scenario is still being logged."""


class TestModeNotReady(RuntimeError):
    """The test communicator was not prepared yet (POST /test-mode/device)."""


def _tools() -> tuple[ModuleType, ModuleType, ModuleType]:
    """simulate_device, sim_scenarios and make_fixtures, imported from tools/ on first use."""
    if not (TOOLS_DIR / "simulate_device.py").is_file():
        raise TestModeUnavailable(f"De simulator ontbreekt ({TOOLS_DIR})")
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    import sim_scenarios  # noqa: PLC0415 - lives in tools/
    import simulate_device  # noqa: PLC0415 - lives in tools/

    return simulate_device, sim_scenarios, sim_scenarios.make_fixtures


def scenario_list() -> list[dict[str, Any]]:
    """The scenarios of tools/sim_scenarios.py with their steps, for the drawer's picker."""
    _, sim_scenarios, _ = _tools()
    return [
        {
            "name": name,
            "steps": [{"name": step.name, "description": step.description} for step in make()],
        }
        for name, make in sim_scenarios.SCENARIOS.items()
    ]


def outing_step(
    outdoor_minutes: int,
    runs: int,
    run_seconds: int,
    place: str = "outdoor",
    close_indoor_minutes: int = DEFAULT_SETTINGS.outing_close_indoor_minutes,
) -> Any:
    """One afternoon: 2 min indoors, `outdoor_minutes` outside with `runs` runs of `run_seconds` spread
    evenly, then `close_indoor_minutes` indoor minutes to close the outing (game setting).
    The log ends now (Step.chunks shifts the times)."""
    _, sim_scenarios, make_fixtures = _tools()
    if not 1 <= outdoor_minutes <= MAX_OUTDOOR_MINUTES:
        raise ValueError(f"minuten buiten moet 1 t/m {MAX_OUTDOOR_MINUTES} zijn")
    if runs < 0 or not 1 <= run_seconds <= MAX_RUN_SECONDS:
        raise ValueError(f"een sprint duurt 1 t/m {MAX_RUN_SECONDS} seconden")
    span = outdoor_minutes * 60
    if runs * (run_seconds + 3) > span:
        raise ValueError("zoveel sprints passen niet in de tijd buiten")
    if place not in ("outdoor", "doorstep"):
        raise ValueError("plek moet outdoor of doorstep zijn")

    def make() -> list[dict[str, Any]]:
        session = make_fixtures.Session(sim_scenarios.new_session_id(), datetime(2026, 1, 1, 12, tzinfo=UTC))
        session.minutes("indoor", 2).minutes(place, outdoor_minutes)
        session.minutes("indoor", close_indoor_minutes)
        slot = span // runs if runs else 0
        for index in range(runs):
            session.run(2 * 60 + index * slot + (slot - run_seconds) // 2, "r" * run_seconds)
        return session.chunks()

    description = f"{outdoor_minutes} min buiten, {runs}× rennen van {run_seconds} s"
    return sim_scenarios.Step("eigen_rondje", description, None, make)


class TestCommunicator:
    __test__ = False  # not a pytest test class

    def __init__(self) -> None:
        self.password: str | None = None
        self.simulator: Any = None
        self._task: asyncio.Task[None] | None = None
        self.last_step: str | None = None
        self.last_error: str | None = None

    # --- Preparing the device ---

    async def prepare(self, db: AsyncSession, iot: IotService) -> Device:
        """Makes the device and its broker account (or gives the existing one a new password, kept only in
        memory), gives it a login code, and creates the simulator."""
        simulate_device, sim_scenarios, _ = _tools()
        device = await db.scalar(select(Device).where(Device.device_id == DEVICE_ID))
        password = secrets.token_urlsafe(24)
        if device is None:
            await iot.broker.dynsec(dynsec.delete_device(DEVICE_ID), ignore_errors=True)
            await iot.broker.dynsec(dynsec.create_device(DEVICE_ID, password))
            device = Device(device_id=DEVICE_ID, name=DEVICE_NAME, created_at=datetime.now(UTC))
            db.add(device)
        elif self.password is None:
            await iot.broker.dynsec(dynsec.set_password(DEVICE_ID, password))
        else:
            password = self.password
        if device.login_code is None:
            device.login_code = await self._free_code(db)
        await db.commit()
        await db.refresh(device)
        if self.password is None:
            await publish_mode(iot.broker, device)
            await publish_compass(iot.broker, db, device)
        self.password = password
        if self.simulator is None:
            self.simulator = simulate_device.Simulator(
                DEVICE_ID, TELEMETRY_INTERVAL_S, store=sim_scenarios.ChunkStore()
            )
        return device

    @staticmethod
    async def _free_code(db: AsyncSession) -> str:
        used = set((await db.scalars(select(Device.login_code).where(Device.login_code.is_not(None)))).all())
        while True:
            code = f"{secrets.randbelow(10_000):04d}"
            if code not in used:
                return code

    async def link(self, db: AsyncSession, iot: IotService) -> Device:
        """Links the test communicator to the player, like the first player login with its code."""
        device = await self.prepare(db, iot)
        if device.player_id is None:
            player = await ensure_player(db)
            await link_device(db, device, player)
            await publish_pending_game_events(db, iot.hub)
            await db.refresh(device)
            await publish_mode(iot.broker, device)
            await publish_compass(iot.broker, db, device)
            await notify_console(player.id)
        return device

    # --- The connection ---

    @property
    def connected(self) -> bool:
        return self.simulator is not None and self.simulator.client is not None

    @property
    def running(self) -> bool:
        return self._task is not None and not self._task.done()

    def connect(self) -> None:
        if self.simulator is None or self.password is None:
            raise TestModeNotReady("Maak eerst de test-communicator aan")
        if not self.running:
            self.last_error = None
            self._task = asyncio.create_task(self._run(), name="test-communicator")

    async def disconnect(self) -> None:
        """Switched off: the simulator says offline (retained) and closes the connection."""
        task, self._task = self._task, None
        if task is None:
            return
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    async def _run(self) -> None:
        simulate_device, _, _ = _tools()
        simulator = self.simulator
        topic = contract.topic(DEVICE_ID, contract.KIND_STATUS)
        offline = simulate_device.payload(state=contract.STATE_OFFLINE)
        will = aiomqtt.Will(topic, offline, qos=1, retain=True)
        while True:
            try:
                async with aiomqtt.Client(
                    settings.MQTT_HOST,
                    settings.MQTT_PORT,
                    username=DEVICE_ID,
                    password=self.password,
                    identifier=DEVICE_ID,
                    will=will,
                    tls_context=ssl.create_default_context() if settings.MQTT_TLS else None,
                ) as client:
                    try:
                        await simulator.run(client)
                    finally:
                        with contextlib.suppress(aiomqtt.MqttError):
                            await client.publish(topic, offline, 1, retain=True)
            except aiomqtt.MqttError as error:
                self.last_error = f"Broker niet bereikbaar ({error})"
                logger.warning("Test-communicator: %s; opnieuw over %.0f s", self.last_error, RECONNECT_S)
            await asyncio.sleep(RECONNECT_S)

    # --- The log ---

    @property
    def playing(self) -> bool:
        playback = self.simulator.playback if self.simulator is not None else None
        return playback is not None and not playback.done()

    def set_speed(self, speed: float) -> None:
        _, sim_scenarios, _ = _tools()
        if self.simulator is None:
            raise TestModeNotReady("Maak eerst de test-communicator aan")
        self.simulator.speed = speed
        self.simulator.sender.resend_after = sim_scenarios.resend_after_for(speed)

    def play(self, steps: tuple[Any, ...]) -> None:
        """Logs the steps one after another (each step waits until its chunks are acknowledged); while offline
        they are kept and sent at the next connect."""
        if self.simulator is None:
            raise TestModeNotReady("Maak eerst de test-communicator aan")
        if self.playing:
            raise TestModeBusy("Er wordt nog een rondje gelogd")
        self.simulator.scenario = steps
        self.last_step = ", ".join(step.name for step in steps)
        self.simulator.playback = asyncio.create_task(self.simulator.play(), name="test-communicator-log")

    def play_scenario(self, name: str, step: int | None = None) -> None:
        _, sim_scenarios, _ = _tools()
        self.play(sim_scenarios.steps(name, step))

    def clear_log(self) -> None:
        """Throws away what is not sent or acknowledged yet, and stops a running scenario."""
        simulator = self.simulator
        if simulator is None:
            return
        if simulator.playback is not None:
            simulator.playback.cancel()
            simulator.playback = None
        simulator.unlogged = []
        simulator.store.clear()
        simulator.sender.reconnected()

    def status(self) -> dict[str, Any]:
        simulator = self.simulator
        sender = simulator.sender if simulator is not None else None
        return {
            "prepared": simulator is not None,
            "connected": self.connected,
            "connecting": self.running and not self.connected,
            "error": self.last_error,
            "mode": simulator.mode if simulator is not None else None,
            "compass_mode": simulator.compass_mode if simulator is not None else None,
            "speed": simulator.speed if simulator is not None else None,
            "playing": self.playing,
            "last_step": self.last_step,
            "unlogged": len(simulator.unlogged) if simulator is not None else 0,
            "pending": len(simulator.store) if simulator is not None else 0,
            "sent": sender.sent if sender is not None else 0,
            "acked": sender.acked if sender is not None else 0,
        }


test_communicator = TestCommunicator()


def get_test_communicator() -> TestCommunicator:
    return test_communicator
