from datetime import UTC, datetime
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, computed_field

from app.iot.contract import DEVICE_ID_PATTERN
from app.models.device import CompassMode, DeviceMode


def _as_utc(value: datetime) -> datetime:
    # SQLite returns times without zone; they are stored in UTC, so say so (the browser shows local time)
    return value if value.tzinfo else value.replace(tzinfo=UTC)


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]


class ComponentRead(BaseModel):
    state: str = Field(description="ok | missing | error | unchecked (component_states in het contract)")
    detail: str | None = None


class CompassTarget(BaseModel):
    """The place the ring points to: the open go_to_place quest of the linked player (no coordinates)."""

    quest_id: int
    place_id: int
    place_name: str
    radius_m: int = Field(description="Aankomststraal in meters (5-30)")


class CompassState(BaseModel):
    """The compass of a device as the app shows it on #9 (app/services/compass.py builds it)."""

    mode: CompassMode = Field(description="off | north | quest (gekozen op #9)")
    target: CompassTarget | None = Field(
        description="Het doel bij mode quest met een open opdracht naar een plek; anders null"
    )


class CompassUpdate(BaseModel):
    """PUT /devices/{device_id}/compass: the compass mode of the led ring."""

    model_config = ConfigDict(extra="forbid")

    mode: CompassMode


class DeviceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Naam voor mensen, bijv. 'Kas links'")
    device_id: str | None = Field(
        None,
        pattern=DEVICE_ID_PATTERN,
        description="Vaste id in de topics; leeg = afgeleid van de naam",
    )


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    device_id: str
    name: str
    online: bool
    last_seen_at: UtcDatetime | None
    firmware: str | None
    board: str | None
    # From the last info message; None until a device with newer firmware has connected
    ip: str | None
    reset_reason: str | None
    # State per part (components message, keys from component_ids in the contract); None until a device with
    # newer firmware has connected. A state or part this backend does not know is passed on as is.
    components: dict[str, ComponentRead] | None = None
    components_at: UtcDatetime | None = None
    # Onboarding (sprint 5): the 4-digit code, the linked player and the mode of the head
    login_code: str | None = Field(None, description="De code van 4 cijfers; null = nog geen code gekozen")
    player_id: int | None = Field(None, description="De gekoppelde speler; null = niet gekoppeld")
    mode: DeviceMode = DeviceMode.UNLINKED
    # Compass on the led ring (sprint 5b): the chosen mode and the resolved target; not a column, built with
    # app/services/compass.py `device_read` (DeviceRead.model_validate(device) alone does not work)
    compass: CompassState
    created_at: UtcDatetime


class DeviceCredentials(BaseModel):
    """Shown once: the device stores them, the backend does not keep the password."""

    device_id: str
    mqtt_username: str
    mqtt_password: str
    # Broker address for a device; empty in development (tools/provision_device.py uses the laptop's address)
    mqtt_uri: str


class DeviceCreated(DeviceRead):
    credentials: DeviceCredentials


class TelemetryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    received_at: UtcDatetime
    uptime_ms: int
    data: dict[str, Any]


class CommandCreate(BaseModel):
    name: str = Field(..., description="Naam van het commando uit contract/messages.json, bijv. 'blink'")
    args: dict[str, Any] = Field(default_factory=dict)


class CommandRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    args: dict[str, Any]
    status: str
    error: str | None
    created_at: UtcDatetime
    acked_at: UtcDatetime | None

    @computed_field
    @property
    def latency_ms(self) -> int | None:
        """Round trip in ms from sending to the ack (a ping measures the connection); None without an ack."""
        if self.acked_at is None:
            return None
        return round((self.acked_at - self.created_at).total_seconds() * 1000)


class MessageRead(BaseModel):
    """One raw MQTT message from the journal (in memory, the last 2000 per device)."""

    seq: int
    at: datetime
    device_id: str
    direction: str = Field(description="in = van het apparaat, out = naar het apparaat")
    topic: str
    kind: str | None
    size: int = Field(description="Lengte van de payload in bytes")
    raw: str = Field(description="De payload als tekst, ingekort tot 4096 tekens")
    parsed: Any = Field(None, description="De JSON van de payload; null als het geen JSON is")
    valid: bool = Field(description="Klopt het bericht met het contract?")
    error: str | None = Field(None, description="Waarom het contract het bericht afkeurt")


class LoginCodeUpdate(BaseModel):
    """PUT /devices/{device_id}/login-code: the 4-digit code; null clears it."""

    model_config = ConfigDict(extra="forbid")

    login_code: str | None = Field(pattern=r"^[0-9]{4}$", description="Precies 4 cijfers, of null")
