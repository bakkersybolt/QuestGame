"""The meters and lamps of the communicator on the console: nine rows per player, made when linking."""

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.player import Player


class MeterKey(StrEnum):
    """Three meters, then six lamps, in the order of the console."""

    TEMPERATURE = "temperature"
    COMPASS = "compass"
    BATTERY = "battery"
    CONNECTION = "connection"
    MOVEMENT = "movement"
    LOCATION = "location"
    LIGHT = "light"
    MICROPHONE = "microphone"
    CAMERA = "camera"


class MeterState(StrEnum):
    WORKING = "working"
    NEEDS_REPAIR = "needs_repair"


# Working at the start (assumption, option 1 of .docs/open-vragen/meters-op-controlescherm.md)
WORKING_AT_START = frozenset({MeterKey.BATTERY, MeterKey.MOVEMENT, MeterKey.CONNECTION})


class Meter(Base):
    __tablename__ = "meters"
    __table_args__ = (UniqueConstraint("player_id", "key", name="uq_meters_player_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    # MeterKey
    key: Mapped[str] = mapped_column(String(16))
    # MeterState
    state: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    player: Mapped["Player"] = relationship(back_populates="meters")
