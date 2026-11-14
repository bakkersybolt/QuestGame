"""Models package: importing it registers all entities on Base.metadata."""

from app.models.device import Command, CompassMode, Device, DeviceMode, Telemetry
from app.models.game_event import GameEvent, GameEventKind
from app.models.game_settings import GameSettings
from app.models.guardian import Guardian, GuardianElement, GuardianStatus
from app.models.log import LogChunk, LogSession
from app.models.message import Message, MessageKind
from app.models.meter import Meter, MeterKey, MeterState
from app.models.outing import Outing, OutingResult, OutingStatus
from app.models.play_area import Place, PlayArea
from app.models.player import Player
from app.models.quest import Quest, QuestSource, QuestStatus
from app.models.sensor_minute import SensorMinute
from app.models.yard_feature import YardFeature

__all__ = [
    "Command",
    "CompassMode",
    "Device",
    "DeviceMode",
    "GameEvent",
    "GameEventKind",
    "GameSettings",
    "Guardian",
    "GuardianElement",
    "GuardianStatus",
    "LogChunk",
    "LogSession",
    "Message",
    "MessageKind",
    "Meter",
    "MeterKey",
    "MeterState",
    "Outing",
    "OutingResult",
    "OutingStatus",
    "Place",
    "PlayArea",
    "Player",
    "Quest",
    "QuestSource",
    "QuestStatus",
    "SensorMinute",
    "Telemetry",
    "YardFeature",
]
