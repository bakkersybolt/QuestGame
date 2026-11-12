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
    parent_quest_id: int | None = Field(
        description="Bij een vervolgopdracht: de opdracht die deels gehaald was"
    )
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


class ConsoleSync(BaseModel):
    """Whether the log of the communicator is coming in (#2 "Log komt binnen")."""

    receiving: bool = Field(description="true zolang er een rondje binnenkomt (status receiving)")
    chunks_pending: int = Field(
        ge=0, description="Ontvangen stukken van rondjes die nog binnenkomen; 0 als er niets binnenkomt"
    )
    last_chunk_at: UtcDatetime | None = Field(
        description="Wanneer het laatste logstuk binnenkwam; null als er nooit een kwam"
    )


class ConsoleSeries(BaseModel):
    """Where the player is in the series after the first contact (ONBOARDING_SERIES)."""

    step: int = Field(ge=1, description="De stap van de open opdracht, vanaf 1")
    total: int = Field(ge=1)


class ConsoleRead(BaseModel):
    player: PlayerRead
    rank: str = Field(description="Vaste tekst, bijv. 'Nieuwe wachter'")
    guardians: list[GuardianRead] = Field(description="Altijd vier: fire, wind, ice, water")
    meters: list[MeterRead] = Field(description="Negen, in de volgorde van MeterKey")
    quest: QuestRead | None = Field(description="De open opdracht; null als er geen openstaat")
    messages: list[PlayerMessageRead] = Field(description="De laatste 20, nieuwste eerst")
    device: ConsoleDevice
    sync: ConsoleSync
    series: ConsoleSeries | None = Field(description="null buiten de reeks na het eerste contact")
    fully_charged: bool = Field(description="true na de reeks: energie 100 en geen nieuwe opdracht")
