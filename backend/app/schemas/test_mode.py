"""Test mode (DEBUG only): the state of the test communicator and what the drawer can make it do."""

from typing import Literal

from pydantic import BaseModel, Field

from app.testmode.communicator import MAX_OUTDOOR_MINUTES, MAX_RUN_SECONDS


class TestModeStatus(BaseModel):
    device_id: str
    # Does the device exist (database) and run the simulator in this backend process?
    exists: bool
    prepared: bool
    connected: bool
    connecting: bool
    error: str | None
    login_code: str | None
    linked: bool
    # What the simulator heard from the backend (retained topics mode and compass)
    mode: str | None
    compass_mode: str | None
    # Log minutes per real second; 0 = everything at once
    speed: float | None
    playing: bool
    last_step: str | None
    # Chunks of the running step not logged yet, and logged but not acknowledged yet
    unlogged: int
    pending: int
    sent: int
    acked: int


class TestOutingCreate(BaseModel):
    outdoor_minutes: int = Field(10, ge=1, le=MAX_OUTDOOR_MINUTES)
    runs: int = Field(0, ge=0, le=30)
    run_seconds: int = Field(22, ge=1, le=MAX_RUN_SECONDS)
    # doorstep = just outside the door (fewer satellites, weak home wifi)
    place: Literal["outdoor", "doorstep"] = "outdoor"


class TestScenarioCreate(BaseModel):
    name: str
    step: int | None = Field(None, ge=1)


class TestSpeedUpdate(BaseModel):
    speed: float = Field(ge=0, le=3600)


class TestScenarioStep(BaseModel):
    name: str
    description: str


class TestScenario(BaseModel):
    name: str
    steps: list[TestScenarioStep]
