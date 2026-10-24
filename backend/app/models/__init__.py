"""Models package: importing it registers all entities on Base.metadata."""

from app.models.device import Command, Device, Telemetry

__all__ = [
    "Command",
    "Device",
    "Telemetry",
]
