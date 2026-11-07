"""Devices (ESP32's), their measurements and the commands sent to them."""

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.log import LogSession
    from app.models.outing import Outing
    from app.models.player import Player


class DeviceMode(StrEnum):
    """The state of a communicator for its head and voice (modes in the contract; retained topic `mode`)."""

    UNLINKED = "unlinked"
    LOW_ENERGY = "low_energy"
    CONNECTED = "connected"


class CompassMode(StrEnum):
    """What the led ring shows as a compass needle, chosen per device on #9.

    `quest` points to the place of the player's open quest; the backend turns it into the contract's `target`
    (or `off` without such a quest) on the retained topic `compass` (app/services/compass.py).
    """

    OFF = "off"
    NORTH = "north"
    QUEST = "quest"


class Device(Base):
    __tablename__ = "devices"
    # NULL does not count as a duplicate: devices without a code are fine
    __table_args__ = (UniqueConstraint("login_code", name="uq_devices_login_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Also the MQTT username and client id, and part of every topic: devices/<device_id>/...
    device_id: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    online: Mapped[bool] = mapped_column(Boolean, default=False)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    firmware: Mapped[str | None] = mapped_column(String(32), nullable=True)
    board: Mapped[str | None] = mapped_column(String(32), nullable=True)
    # From the last info message (optional in the contract): local address, reason of the last start
    ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    reset_reason: Mapped[str | None] = mapped_column(String(16), nullable=True)
    # From the last components message: {<component id>: {"state": ..., "detail": ...}}; None until a device
    # with firmware 0.3.0 or newer has connected
    components: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    components_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # The 4-digit code under the screw cap (player login); readable on purpose, the login brake does the work
    login_code: Mapped[str | None] = mapped_column(String(4), nullable=True)
    # Set at the first successful player login with the code; None = not linked
    player_id: Mapped[int | None] = mapped_column(
        ForeignKey("players.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # DeviceMode: the last value sent (retained) on the topic `mode`; publish it after a change (publish_mode)
    mode: Mapped[str] = mapped_column(
        String(16), default=DeviceMode.UNLINKED, server_default=DeviceMode.UNLINKED.value
    )
    # CompassMode; the resolved message goes (retained) on the topic `compass` (publish_compass)
    compass_mode: Mapped[str] = mapped_column(
        String(8), default=CompassMode.QUEST, server_default=CompassMode.QUEST.value
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    player: Mapped["Player | None"] = relationship(back_populates="devices")
    telemetry: Mapped[list["Telemetry"]] = relationship(
        back_populates="device", cascade="all, delete-orphan", passive_deletes=True
    )
    commands: Mapped[list["Command"]] = relationship(
        back_populates="device", cascade="all, delete-orphan", passive_deletes=True
    )
    log_sessions: Mapped[list["LogSession"]] = relationship(
        back_populates="device", cascade="all, delete-orphan", passive_deletes=True
    )
    outings: Mapped[list["Outing"]] = relationship(
        back_populates="device", cascade="all, delete-orphan", passive_deletes=True
    )


class Telemetry(Base):
    __tablename__ = "telemetry"
    __table_args__ = (Index("ix_telemetry_device_received", "device_pk", "received_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_pk: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    uptime_ms: Mapped[int] = mapped_column(Integer)
    data: Mapped[dict[str, Any]] = mapped_column(JSON)

    device: Mapped[Device] = relationship(back_populates="telemetry")


class Command(Base):
    __tablename__ = "commands"

    # The id in the cmd message; the device sends it back in its ack
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    device_pk: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(32))
    args: Mapped[dict[str, Any]] = mapped_column(JSON)
    # sent -> acked | failed
    status: Mapped[str] = mapped_column(String(16), default="sent")
    error: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    acked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    device: Mapped[Device] = relationship(back_populates="commands")
