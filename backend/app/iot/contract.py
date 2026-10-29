"""The contract between firmware and backend: the Python side of contract/messages.json.

Change it only together with the firmware (firmware/lib/contract/) and tools/: skill `device-koppeling`.
tests/test_contract.py checks that the constants below match contract/messages.json and the firmware.
"""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

VERSION = 1

TOPIC_PREFIX = "devices"
KIND_TELEMETRY = "telemetry"
KIND_STATUS = "status"
KIND_INFO = "info"
KIND_LOG = "log"
KIND_ACK = "ack"
KIND_CMD = "cmd"
KIND_LIVE = "live"

# Published by the devices (the backend subscribes to these), with their QoS
DEVICE_KINDS = {KIND_TELEMETRY: 0, KIND_STATUS: 1, KIND_INFO: 1, KIND_LOG: 0, KIND_ACK: 1, KIND_LIVE: 0}
CMD_QOS = 1

STATE_ONLINE = "online"
STATE_OFFLINE = "offline"
STATES = (STATE_ONLINE, STATE_OFFLINE)
LOG_LEVELS = ("debug", "info", "warn", "error")

# Reason of the previous start of a device (info.reset_reason)
RESET_REASONS = (
    "power_on",
    "software",
    "panic",
    "watchdog",
    "brownout",
    "deep_sleep",
    "ota_rollback",
    "unknown",
)

CMD_BLINK = "blink"
BLINK_TIMES_MIN = 1
BLINK_TIMES_MAX = 20
BLINK_TIMES_DEFAULT = 3

CMD_PING = "ping"

CMD_LIVE = "live"
LIVE_SECONDS_MIN = 0  # 0 stops a running live stream
LIVE_SECONDS_MAX = 300
LIVE_SECONDS_DEFAULT = 60
LIVE_RATE_HZ_MIN = 1
LIVE_RATE_HZ_MAX = 10
LIVE_RATE_HZ_DEFAULT = 5

ERROR_UNKNOWN_COMMAND = "unknown_command"
ERROR_INVALID_ARGS = "invalid_args"
ERROR_UNSUPPORTED_VERSION = "unsupported_version"
ERROR_BUSY = "busy"  # e.g. live while an OTA update runs
ERRORS = (ERROR_UNKNOWN_COMMAND, ERROR_INVALID_ARGS, ERROR_UNSUPPORTED_VERSION, ERROR_BUSY)

DEVICE_ID_PATTERN = r"^[a-z0-9][a-z0-9-]{1,31}$"


def topic(device_id: str, kind: str) -> str:
    return f"{TOPIC_PREFIX}/{device_id}/{kind}"


def parse_topic(value: str) -> tuple[str, str] | None:
    """`devices/<device_id>/<kind>` -> (device_id, kind); None for any other topic."""
    parts = value.split("/")
    if len(parts) != 3 or parts[0] != TOPIC_PREFIX or not parts[1]:
        return None
    return parts[1], parts[2]


class Message(BaseModel):
    v: int

    @field_validator("v")
    @classmethod
    def _current_version(cls, value: int) -> int:
        if value != VERSION:
            raise ValueError(f"unsupported contract version {value} (backend speaks {VERSION})")
        return value


class Telemetry(Message):
    uptime_ms: int = Field(ge=0)
    data: dict[str, float | int | str | bool]


class Status(Message):
    state: Literal["online", "offline"]


class Info(Message):
    firmware: str = Field(max_length=32)
    board: str = Field(max_length=32)
    # Optional: older firmware does not send them
    ip: str | None = Field(default=None, max_length=45)
    # One of RESET_REASONS; a plain string, so a new reason from newer firmware keeps the message valid
    reset_reason: str | None = Field(default=None, max_length=16)


class Log(Message):
    level: Literal["debug", "info", "warn", "error"]
    msg: str = Field(max_length=500)


class Ack(Message):
    id: str
    ok: bool
    error: str | None = None


class Live(Message):
    """Same shape as Telemetry, but a separate class: live data is passed on and never stored."""

    uptime_ms: int = Field(ge=0)
    data: dict[str, float | int | str | bool]


class Command(Message):
    id: str
    name: str
    args: dict[str, Any] = {}


DEVICE_MESSAGES: dict[str, type[Message]] = {
    KIND_TELEMETRY: Telemetry,
    KIND_STATUS: Status,
    KIND_INFO: Info,
    KIND_LOG: Log,
    KIND_ACK: Ack,
    KIND_LIVE: Live,
}


class BlinkArgs(BaseModel):
    times: int = Field(default=BLINK_TIMES_DEFAULT, ge=BLINK_TIMES_MIN, le=BLINK_TIMES_MAX)


class PingArgs(BaseModel):
    """No arguments: the device acks at once and the backend computes latency_ms."""


class LiveArgs(BaseModel):
    seconds: int = Field(default=LIVE_SECONDS_DEFAULT, ge=LIVE_SECONDS_MIN, le=LIVE_SECONDS_MAX)
    rate_hz: int = Field(default=LIVE_RATE_HZ_DEFAULT, ge=LIVE_RATE_HZ_MIN, le=LIVE_RATE_HZ_MAX)


# Arguments per command; a command that is not in here does not exist
COMMAND_ARGS: dict[str, type[BaseModel]] = {
    CMD_BLINK: BlinkArgs,
    CMD_PING: PingArgs,
    CMD_LIVE: LiveArgs,
}
