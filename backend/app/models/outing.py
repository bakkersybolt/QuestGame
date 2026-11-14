"""Outings (rondjes, sprint 6): periods outside, derived by the backend from the log (app/models/log.py).

Rules (build plan sprint 6, Besluiten): an outing starts at the first outdoor minute, gaps of at most 2
indoor minutes belong to it, it is closed after OUTING_CLOSE_INDOOR_MINUTES indoor minutes in a row or at a
session change, and an outing of less than 2 outdoor minutes is thrown away.
"""

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.device import Device
    from app.models.log import LogSession
    from app.models.quest import Quest


class OutingStatus(StrEnum):
    """receiving -> closed -> evaluated (evaluated again by POST /outings/{id}/evaluate)."""

    # Chunks are still coming in: the outing may grow (replaces `open` from the design, see #7)
    RECEIVING = "receiving"
    # Ended (5 indoor minutes in a row, or a session change); waiting for the evaluation
    CLOSED = "closed"
    EVALUATED = "evaluated"


class Outing(Base):
    __tablename__ = "outings"
    # #6 lists the outings newest first, optionally per device
    __table_args__ = (Index("ix_outings_device_started", "device_pk", "started_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_pk: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    # The session the outing was cut from (an outing never spans two sessions); None once the session is gone
    log_session_id: Mapped[int | None] = mapped_column(
        ForeignKey("log_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # The quest that was open when the outing started; None = no open quest (or the quest was deleted)
    quest_id: Mapped[int | None] = mapped_column(
        ForeignKey("quests.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # First outdoor minute (real time)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # End of the last outdoor minute; None while receiving
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # OutingStatus
    status: Mapped[str] = mapped_column(
        String(16), default=OutingStatus.RECEIVING, server_default=OutingStatus.RECEIVING.value
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    device: Mapped["Device"] = relationship(back_populates="outings")
    log_session: Mapped["LogSession | None"] = relationship()
    quest: Mapped["Quest | None"] = relationship()
    result: Mapped["OutingResult | None"] = relationship(
        back_populates="outing", cascade="all, delete-orphan", passive_deletes=True, uselist=False
    )


class OutingResult(Base):
    """What the backend measured and decided for one outing (1 to 1). A recalculation replaces the measurement
    and `details`, never `energy_gained` (energy and quest changes happen once, at the first evaluation)."""

    __tablename__ = "outing_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    outing_id: Mapped[int] = mapped_column(ForeignKey("outings.id", ondelete="CASCADE"), unique=True)
    # Time outside according to the outdoor score
    outdoor_seconds: Mapped[int] = mapped_column(Integer)
    steps: Mapped[int] = mapped_column(Integer)
    # Runs: [{"start_s": int, "duration_s": int}], seconds from the start of the outing
    runs: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    # None = no quest was open; else whether the quest was fully done
    passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    # Added to players.comm_energy at the first evaluation (whole number, may be 0)
    energy_gained: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    # Part of the quest that was done, 0-1; None without a quest
    fraction: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Per requirement: [{"requirement", "asked", "measured", "met"}]
    details: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    # Per minute: [{"minute": int, "activity": {"s": int, "w": int, "r": int}, "outdoor_score": float}], so
    # #7 does not have to calculate again
    timeline: Mapped[list[dict[str, Any]]] = mapped_column(JSON)
    # False = Open-Meteo gave no weather: the score used only satellites and wifi
    weather_used: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    # The game_settings version this result was calculated with (0 = the defaults; sprint 6b)
    settings_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    outing: Mapped[Outing] = relationship(back_populates="result")
