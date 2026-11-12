"""The contract between firmware and backend: the Python side of contract/messages.json.

Change it only together with the firmware (firmware/lib/contract/) and tools/: skill `device-koppeling`.
tests/test_contract.py checks that the constants below match contract/messages.json and the firmware.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

VERSION = 1

TOPIC_PREFIX = "devices"
KIND_TELEMETRY = "telemetry"
KIND_STATUS = "status"
KIND_INFO = "info"
KIND_LOG = "log"
KIND_ACK = "ack"
KIND_CMD = "cmd"
KIND_LIVE = "live"
KIND_COMPONENTS = "components"
KIND_DIAG = "diag"
KIND_MODE = "mode"
KIND_COMPASS = "compass"
KIND_LOG_CHUNK = "log_chunk"  # device -> backend: one chunk of the continuous log
KIND_LOG_CHUNK_ACK = "log_chunk_ack"  # backend -> device: the chunk is stored, the device may delete it

# Published by the devices (the backend subscribes to these), with their QoS
DEVICE_KINDS = {
    KIND_TELEMETRY: 0,
    KIND_STATUS: 1,
    KIND_INFO: 1,
    KIND_LOG: 0,
    KIND_ACK: 1,
    KIND_LIVE: 0,
    KIND_COMPONENTS: 1,
    KIND_DIAG: 0,
    KIND_LOG_CHUNK: 1,
}
CMD_QOS = 1
# Published by the backend, retained: a device gets the last value after every (re)connect
MODE_QOS = 1
MODE_RETAIN = True
COMPASS_QOS = 1
COMPASS_RETAIN = True
# Published by the backend for every stored (or already known) log chunk; not retained
LOG_CHUNK_ACK_QOS = 1
LOG_CHUNK_ACK_RETAIN = False

# The state of a communicator for its head and voice (modes in the contract); devices.mode holds the last sent
MODE_UNLINKED = "unlinked"  # not linked to a player yet: head blinks red, "Niet verbonden. Log in."
MODE_LOW_ENERGY = "low_energy"  # linked, low communication energy: head calm grey
MODE_CONNECTED = "connected"  # linked with enough energy (later): head soft white
MODES = (MODE_UNLINKED, MODE_LOW_ENERGY, MODE_CONNECTED)

# What the led ring shows as a compass needle (compass_modes in the contract); the device keeps the last
# one in NVS
COMPASS_OFF = "off"  # no compass: the head as with mode; default, also without a stored value
COMPASS_NORTH = "north"  # ice blue led(s) towards geographic north
COMPASS_TARGET = "target"  # gold led(s) towards the target; green pulsing ring within radius_m
COMPASS_MODES = (COMPASS_OFF, COMPASS_NORTH, COMPASS_TARGET)
# Arrival radius of a target in metres (compass_radius_m in the contract)
COMPASS_RADIUS_M_MIN = 5
COMPASS_RADIUS_M_MAX = 30

# Fixed sentences of the communicator: key -> text (phrases in the contract); WAV files on the device
PHRASE_NOT_CONNECTED_LOG_IN = "not_connected_log_in"
PHRASE_CONNECTED_LOW_ENERGY = "connected_low_energy"
PHRASES = {
    PHRASE_NOT_CONNECTED_LOG_IN: "Niet verbonden. Log in.",
    PHRASE_CONNECTED_LOW_ENERGY: "Verbonden. Energie laag.",
}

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

# The parts of the controller (components message), in the order the app shows them
COMPONENT_IDS = (
    "imu",
    "compass",
    "climate",
    "gps",
    "battery",
    "camera",
    "storage",
    "microphone",
    "speaker",
    "led_ring",
    "keypad",
    "button",
)
COMPONENT_OK = "ok"  # found and working
COMPONENT_MISSING = "missing"  # not found: not connected or no answer
COMPONENT_ERROR = "error"  # found, but starting or measuring failed
COMPONENT_UNCHECKED = (
    "unchecked"  # cannot check itself (output or button): test it with a command or by pressing
)
COMPONENT_DISABLED = "disabled"  # turned off in the firmware (build flag): not measured
COMPONENT_STATES = (COMPONENT_OK, COMPONENT_MISSING, COMPONENT_ERROR, COMPONENT_UNCHECKED, COMPONENT_DISABLED)

# Telemetry keys of the parts (measurements in contract/messages.json); telemetry may hold other keys too
MEASUREMENTS = (
    "temp_c",
    "humidity",
    "battery_pct",
    "battery_v",
    "gps_sats",
    "steps",
    "accel_g",
    "heading_deg",
    "mic_db",
    "keypad_key",
    "keypad_mv",
    "button_pressed",
    "target_distance_m",
    "target_bearing_deg",
    # Diagnosis of the compass, only in the live stream (tools/compass_axes.py): the calibrated field in the
    # own axes of the LIS3MDL, the acceleration of the LSM6DS3TR-C and the tilt against the aligned "up"
    "mag_x_ut",
    "mag_y_ut",
    "mag_z_ut",
    "acc_x",
    "acc_y",
    "acc_z",
    "tilt_deg",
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

CMD_TEST_LED_RING = "test_led_ring"
TEST_LED_RING_SECONDS_MIN = 1
TEST_LED_RING_SECONDS_MAX = 10
TEST_LED_RING_SECONDS_DEFAULT = 3

CMD_TEST_SPEAKER = "test_speaker"
TEST_SPEAKER_SECONDS_MIN = 1
TEST_SPEAKER_SECONDS_MAX = 3
TEST_SPEAKER_SECONDS_DEFAULT = 1

CMD_TEST_GPS = "test_gps"
TEST_GPS_MINUTES_MIN = 0  # 0 stops a running test
TEST_GPS_MINUTES_MAX = 60
TEST_GPS_MINUTES_DEFAULT = 15
CMD_DIAG = "diag"
DIAG_SECONDS_MIN = 0  # 0 stops the diagnosis of that part
DIAG_SECONDS_MAX = 600
DIAG_SECONDS_DEFAULT = 120
# Parts that can send a diag message (diag_components in the contract)
DIAG_COMPONENTS = ("gps", "microphone")

CMD_PLAY_PHRASE = "play_phrase"

CMD_CALIBRATE_COMPASS = "calibrate_compass"
CALIBRATE_COMPASS_SECONDS_MIN = 10
CALIBRATE_COMPASS_SECONDS_MAX = 60
CALIBRATE_COMPASS_SECONDS_DEFAULT = 20

CMD_SIGNAL = "signal"
# One-off light pattern in the head (signal): `contact` flashes 4x in the colour of a guardian
SIGNAL_PATTERN_CONTACT = "contact"
SIGNAL_PATTERNS = (SIGNAL_PATTERN_CONTACT,)
SIGNAL_COLORS = ("fire", "wind", "ice", "water")

CMD_ALIGN_RING = "align_ring"
# Steps of align_ring: start lights led 0, confirm stores the alignment, cancel stops without storing
ALIGN_RING_STEP_START = "start"
ALIGN_RING_STEP_CONFIRM = "confirm"
ALIGN_RING_STEP_CANCEL = "cancel"
ALIGN_RING_STEPS = (ALIGN_RING_STEP_START, ALIGN_RING_STEP_CONFIRM, ALIGN_RING_STEP_CANCEL)

ERROR_UNKNOWN_COMMAND = "unknown_command"
ERROR_INVALID_ARGS = "invalid_args"
ERROR_UNSUPPORTED_VERSION = "unsupported_version"
ERROR_BUSY = "busy"  # e.g. live while an OTA update runs
ERROR_SENSOR_UNAVAILABLE = "sensor_unavailable"  # the part of a test command did not start
ERROR_NOT_FOUND = "not_found"  # play_phrase: the WAV file of the phrase is not on the device
# The log store is full (at least 8 hours unsynchronised): the device stops logging, blinks orange and says
# so in the `storage` component and as a log line
ERROR_STORAGE_FULL = "storage_full"
ERRORS = (
    ERROR_UNKNOWN_COMMAND,
    ERROR_INVALID_ARGS,
    ERROR_UNSUPPORTED_VERSION,
    ERROR_BUSY,
    ERROR_SENSOR_UNAVAILABLE,
    ERROR_NOT_FOUND,
    ERROR_STORAGE_FULL,
)

# The continuous log (log_chunk in the contract): one chunk is at most one minute
LOG_CHUNK_MAX_SECONDS = 60
# At most this many chunks unacknowledged ahead; resend after LOG_CHUNK_RESEND_AFTER_S without an ack
LOG_CHUNK_WINDOW = 4
LOG_CHUNK_RESEND_AFTER_S = 30
# One signals object every 10 s, so at most 6 per chunk
LOG_SIGNAL_INTERVAL_S = 10
LOG_CHUNK_MAX_SIGNALS = 6
LOG_SESSION_ID_PATTERN = r"^[0-9a-f]{8}$"
LOG_SEQ_MAX = 2_147_483_647
# boot_epoch: unix seconds of the boot, only after NTP (2023-11-14 .. 2038-01-19); None = no clock time
LOG_BOOT_EPOCH_MIN = 1_700_000_000
LOG_BOOT_EPOCH_MAX = 2_147_483_647
LOG_START_MS_MAX = 4_294_967_295  # uptime in ms (uint32 on the device)

# One character per second in `activity` (activity_codes in the contract)
ACTIVITY_STILL = "s"
ACTIVITY_WALK = "w"
ACTIVITY_RUN = "r"
ACTIVITY_UNKNOWN = "-"  # no measurement in that second
ACTIVITY_CODES = (ACTIVITY_STILL, ACTIVITY_WALK, ACTIVITY_RUN, ACTIVITY_UNKNOWN)
# "-" last, so it is a literal inside the character class
ACTIVITY_PATTERN = f"^[{''.join(ACTIVITY_CODES)}]{{1,{LOG_CHUNK_MAX_SECONDS}}}$"

# Limits of the log keys (log_keys in the contract); `steps` is per second, the rest is in `signals`
LOG_STEPS_MIN, LOG_STEPS_MAX = 0, 15
LOG_GPS_SATS_MIN, LOG_GPS_SATS_MAX = 0, 50
LOG_TEMP_C_MIN, LOG_TEMP_C_MAX = -40, 85
LOG_HUMIDITY_MIN, LOG_HUMIDITY_MAX = 0, 100
LOG_WIFI_RSSI_MIN, LOG_WIFI_RSSI_MAX = -127, -1
LOG_BATTERY_PCT_MIN, LOG_BATTERY_PCT_MAX = 0, 100
LOG_TARGET_DISTANCE_M_MIN, LOG_TARGET_DISTANCE_M_MAX = 0, 100_000
LOG_KEYS = ("steps", "gps_sats", "temp_c", "humidity", "wifi_rssi", "battery_pct", "target_distance_m")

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
    # Optional (one of COMPONENT_IDS): the part the line is about; older firmware leaves it out
    component: str | None = Field(default=None, max_length=16)


class Ack(Message):
    id: str
    ok: bool
    error: str | None = None


class Live(Message):
    """Same shape as Telemetry, but a separate class: live data is passed on and never stored."""

    uptime_ms: int = Field(ge=0)
    data: dict[str, float | int | str | bool]


class ComponentState(BaseModel):
    # A plain string (one of COMPONENT_STATES), so a new state from newer firmware keeps the message valid
    state: str = Field(max_length=16)
    # Optional explanation, e.g. the cause with missing or error, or "OV2640 antwoordt" with unchecked
    detail: str | None = Field(default=None, max_length=100)


class Components(Message):
    """The state of every part, as the device sees it now; a part it leaves out is unknown to it."""

    # Keys are COMPONENT_IDS; an unknown key from newer firmware is kept and passed on
    components: dict[str, ComponentState] = Field(max_length=32)


DiagValue = float | int | str | bool | list[str]


class Diag(Message):
    """Diagnosis of one part during the command `diag`; passed on and kept in the journal, never stored."""

    # A plain string (one of DIAG_COMPONENTS), so a new part from newer firmware keeps the message valid
    component: str = Field(max_length=16)
    uptime_ms: int = Field(ge=0)
    data: dict[str, DiagValue] = Field(max_length=64)


class Mode(Message):
    """Backend -> device on the retained topic `mode`."""

    mode: Literal["unlinked", "low_energy", "connected"]


class Compass(Message):
    """Backend -> device on the retained topic `compass`; the target fields only (all three) with target.

    Coordinates are whole micro-degrees, because the contract has no floats.
    """

    mode: Literal["off", "north", "target"]
    lat_e6: int | None = Field(default=None, ge=-90_000_000, le=90_000_000)
    lon_e6: int | None = Field(default=None, ge=-180_000_000, le=180_000_000)
    radius_m: int | None = Field(default=None, ge=COMPASS_RADIUS_M_MIN, le=COMPASS_RADIUS_M_MAX)

    @model_validator(mode="after")
    def _target_fields(self) -> "Compass":
        fields = (self.lat_e6, self.lon_e6, self.radius_m)
        if self.mode == COMPASS_TARGET and any(value is None for value in fields):
            raise ValueError("target needs lat_e6, lon_e6 and radius_m")
        if self.mode != COMPASS_TARGET and any(value is not None for value in fields):
            raise ValueError("only target has lat_e6, lon_e6 and radius_m")
        return self


class LogSignal(BaseModel):
    """The outdoor signals of one moment in a log chunk (every LOG_SIGNAL_INTERVAL_S seconds).

    Every key except `t` is optional: a part without a value leaves it out. `wifi_rssi` has three meanings:
    a number (home wifi seen), None sent explicitly (searched, not visible) or left out (not measured); see
    `home_wifi_visible`. Never a position (privacy).
    """

    t: int = Field(ge=0, le=LOG_CHUNK_MAX_SECONDS - 1, description="Seconds since start_ms")
    gps_sats: int | None = Field(default=None, ge=LOG_GPS_SATS_MIN, le=LOG_GPS_SATS_MAX)
    temp_c: float | None = Field(default=None, ge=LOG_TEMP_C_MIN, le=LOG_TEMP_C_MAX)
    humidity: float | None = Field(default=None, ge=LOG_HUMIDITY_MIN, le=LOG_HUMIDITY_MAX)
    wifi_rssi: int | None = Field(default=None, ge=LOG_WIFI_RSSI_MIN, le=LOG_WIFI_RSSI_MAX)
    battery_pct: int | None = Field(default=None, ge=LOG_BATTERY_PCT_MIN, le=LOG_BATTERY_PCT_MAX)
    target_distance_m: int | None = Field(
        default=None, ge=LOG_TARGET_DISTANCE_M_MIN, le=LOG_TARGET_DISTANCE_M_MAX
    )

    @property
    def home_wifi_visible(self) -> bool | None:
        """True: home wifi seen (wifi_rssi = its strength); False: searched, not seen; None: not measured."""
        if "wifi_rssi" not in self.model_fields_set:
            return None
        return self.wifi_rssi is not None


class LogChunk(Message):
    """Device -> backend on `log_chunk`: one minute (or less) of the continuous log.

    Line i (0-based) of `activity`/`steps` is the second `boot_epoch + start_ms / 1000 + i` (unix seconds);
    without `boot_epoch` the chunk is stored and acknowledged, but does not count for outings. Duplicate =
    same (device, session_id, seq): not stored again, acknowledged again. Store the raw payload, not a dump of
    this model, so `wifi_rssi: null` and a left-out `wifi_rssi` stay different.
    """

    session_id: str = Field(pattern=LOG_SESSION_ID_PATTERN)
    seq: int = Field(ge=0, le=LOG_SEQ_MAX)
    # Required, but may be null (a session that never had clock time)
    boot_epoch: int | None = Field(ge=LOG_BOOT_EPOCH_MIN, le=LOG_BOOT_EPOCH_MAX)
    start_ms: int = Field(ge=0, le=LOG_START_MS_MAX)
    activity: str = Field(pattern=ACTIVITY_PATTERN)
    steps: list[Annotated[int, Field(ge=LOG_STEPS_MIN, le=LOG_STEPS_MAX)]] = Field(
        min_length=1, max_length=LOG_CHUNK_MAX_SECONDS
    )
    signals: list[LogSignal] = Field(max_length=LOG_CHUNK_MAX_SIGNALS)

    @model_validator(mode="after")
    def _lines_fit(self) -> "LogChunk":
        if len(self.steps) != len(self.activity):
            raise ValueError("steps must have one number per second of activity")
        times = [signal.t for signal in self.signals]
        if any(t >= len(self.activity) for t in times):
            raise ValueError("a signal lies after the last second of the chunk")
        if any(later <= earlier for earlier, later in zip(times, times[1:], strict=False)):
            raise ValueError("signals must be in increasing order of t")
        return self

    @property
    def seconds(self) -> int:
        return len(self.activity)


class LogChunkAck(Message):
    """Backend -> device on `log_chunk_ack`: this chunk is stored (or was already known)."""

    session_id: str = Field(pattern=LOG_SESSION_ID_PATTERN)
    seq: int = Field(ge=0, le=LOG_SEQ_MAX)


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
    KIND_COMPONENTS: Components,
    KIND_DIAG: Diag,
    KIND_LOG_CHUNK: LogChunk,
}


class BlinkArgs(BaseModel):
    times: int = Field(default=BLINK_TIMES_DEFAULT, ge=BLINK_TIMES_MIN, le=BLINK_TIMES_MAX)


class PingArgs(BaseModel):
    """No arguments: the device acks at once and the backend computes latency_ms."""


class LiveArgs(BaseModel):
    seconds: int = Field(default=LIVE_SECONDS_DEFAULT, ge=LIVE_SECONDS_MIN, le=LIVE_SECONDS_MAX)
    rate_hz: int = Field(default=LIVE_RATE_HZ_DEFAULT, ge=LIVE_RATE_HZ_MIN, le=LIVE_RATE_HZ_MAX)


class TestLedRingArgs(BaseModel):
    seconds: int = Field(
        default=TEST_LED_RING_SECONDS_DEFAULT, ge=TEST_LED_RING_SECONDS_MIN, le=TEST_LED_RING_SECONDS_MAX
    )


class TestSpeakerArgs(BaseModel):
    seconds: int = Field(
        default=TEST_SPEAKER_SECONDS_DEFAULT, ge=TEST_SPEAKER_SECONDS_MIN, le=TEST_SPEAKER_SECONDS_MAX
    )


class TestGpsArgs(BaseModel):
    minutes: int = Field(default=TEST_GPS_MINUTES_DEFAULT, ge=TEST_GPS_MINUTES_MIN, le=TEST_GPS_MINUTES_MAX)


class DiagArgs(BaseModel):
    component: Literal["gps", "microphone"]
    seconds: int = Field(default=DIAG_SECONDS_DEFAULT, ge=DIAG_SECONDS_MIN, le=DIAG_SECONDS_MAX)


class PlayPhraseArgs(BaseModel):
    phrase: Literal["not_connected_log_in", "connected_low_energy"]


class CalibrateCompassArgs(BaseModel):
    seconds: int = Field(
        default=CALIBRATE_COMPASS_SECONDS_DEFAULT,
        ge=CALIBRATE_COMPASS_SECONDS_MIN,
        le=CALIBRATE_COMPASS_SECONDS_MAX,
    )


class AlignRingArgs(BaseModel):
    step: Literal["start", "confirm", "cancel"]


class SignalArgs(BaseModel):
    pattern: Literal["contact"]
    color: Literal["fire", "wind", "ice", "water"]


# Arguments per command; a command that is not in here does not exist
COMMAND_ARGS: dict[str, type[BaseModel]] = {
    CMD_BLINK: BlinkArgs,
    CMD_PING: PingArgs,
    CMD_LIVE: LiveArgs,
    CMD_TEST_LED_RING: TestLedRingArgs,
    CMD_TEST_SPEAKER: TestSpeakerArgs,
    CMD_TEST_GPS: TestGpsArgs,
    CMD_DIAG: DiagArgs,
    CMD_PLAY_PHRASE: PlayPhraseArgs,
    CMD_CALIBRATE_COMPASS: CalibrateCompassArgs,
    CMD_ALIGN_RING: AlignRingArgs,
    CMD_SIGNAL: SignalArgs,
}
