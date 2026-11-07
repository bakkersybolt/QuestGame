"""The console (#2 Controlescherm, GET /console): everything in one answer; the WebSocket only says "fetch
again".

Display rules (build plan sprint 5): energy as a whole number 0-100; newest message first.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.device import DeviceMode
from app.models.guardian import GuardianElement, GuardianStatus
from app.models.message import MessageKind
from app.models.meter import MeterKey, MeterState
from app.models.quest import QuestSource, QuestStatus
from app.schemas.device import UtcDatetime
from app.schemas.player import PlayerRead


class GuardianRead(BaseModel):
    element: GuardianElement
    status: GuardianStatus
    name: str | None = Field(description="Alleen als de wachter onthuld is (revealed_at); anders null")


class MeterRead(BaseModel):
    key: MeterKey
    state: MeterState
    value: int | str | None = Field(
        description=(
            "Alleen bij working, anders null. battery: laatste battery_pct (geheel getal); "
            "movement: 'active' (telemetrie in de laatste 5 minuten) of 'idle'; "
            "connection: 'weak' (comm_energy < 50), 'good' of 'none' (communicator offline)"
        )
    )


class QuestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: QuestSource
    quest_type: str = Field(description="Sleutel uit de questcatalogus, bijv. run_intervals")
    params: dict[str, Any]
    instruction: str
    energy_reward: int
    status: QuestStatus
    created_at: UtcDatetime


class PlayerMessageRead(BaseModel):
    """A message on the console (`MessageRead` is taken by the raw MQTT journal of /devices)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    guardian_element: GuardianElement | None = Field(description="Afzender; null = de communicator zelf")
    kind: MessageKind
    template_key: str | None
    text: str
    clarity: int = Field(ge=0, le=100, description="Hoeveel er doorkomt; de rest toont de frontend als ▒")
    read_at: UtcDatetime | None
    created_at: UtcDatetime


class ConsoleDevice(BaseModel):
    """The linked communicator."""

    model_config = ConfigDict(from_attributes=True)

    device_id: str
    name: str
    online: bool
    last_seen_at: UtcDatetime | None
    mode: DeviceMode


class ConsoleRead(BaseModel):
    player: PlayerRead
    rank: str = Field(description="Vaste tekst, bijv. 'Nieuwe wachter'")
    guardians: list[GuardianRead] = Field(description="Altijd vier: fire, wind, ice, water")
    meters: list[MeterRead] = Field(description="Negen, in de volgorde van MeterKey")
    quest: QuestRead | None = Field(description="De open opdracht; null als er geen openstaat")
    messages: list[PlayerMessageRead] = Field(description="De laatste 20, nieuwste eerst")
    device: ConsoleDevice
