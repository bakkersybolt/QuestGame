"""Models package: importing it registers all entities on Base.metadata."""

from app.models.device import Command, Device, Telemetry
from app.models.play_area import Place, PlayArea

__all__ = [
    "Command",
    "Device",
    "Place",
    "PlayArea",
    "Telemetry",
]
