"""The four guardians as the player sees them: four rows per player, made when a communicator is linked.

Their names and colours live in the code (and the game bible), not in the database.
"""

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.player import Player


class GuardianElement(StrEnum):
    """Element of a guardian; also the buddy of a player (`players.buddy_element`)."""

    FIRE = "fire"
    WIND = "wind"
    ICE = "ice"
    WATER = "water"


class GuardianStatus(StrEnum):
    OFFLINE = "offline"
    ONLINE = "online"


class Guardian(Base):
    __tablename__ = "guardians"
    __table_args__ = (UniqueConstraint("player_id", "element", name="uq_guardians_player_element"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    # GuardianElement
    element: Mapped[str] = mapped_column(String(8))
    # GuardianStatus
    status: Mapped[str] = mapped_column(
        String(8), default=GuardianStatus.OFFLINE, server_default=GuardianStatus.OFFLINE.value
    )
    # From this moment the console shows the name (Wian, Ysa, ...); None = only the element
    revealed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    player: Mapped["Player"] = relationship(back_populates="guardians")
