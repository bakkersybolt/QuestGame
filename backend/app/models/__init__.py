"""Models package: importing it registers all entities on Base.metadata."""

from app.models.device import Command, CompassMode, Device, DeviceMode, Telemetry
from app.models.guardian import Guardian, GuardianElement, GuardianStatus
from app.models.message import Message, MessageKind
from app.models.meter import Meter, MeterKey, MeterState
from app.models.play_area import Place, PlayArea
from app.models.player import Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.models.yard_feature import YardFeature

__all__ = [
    "Command",
    "CompassMode",
    "Device",
    "DeviceMode",
    "Guardian",
    "GuardianElement",
    "GuardianStatus",
    "Message",
    "MessageKind",
    "Meter",
    "MeterKey",
    "MeterState",
    "Place",
    "PlayArea",
    "Player",
    "Quest",
    "QuestSource",
    "QuestStatus",
    "Telemetry",
    "YardFeature",
]
