"""Messages on the console: from a guardian, or from the communicator itself (no guardian)."""

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.player import Player


class MessageKind(StrEnum):
    TEXT = "text"
    # In the PoC a noisy video screen without picture
    VIDEO = "video"


class Message(Base):
    __tablename__ = "messages"
    # A fixed message comes only once per player; NULL (free text) does not count as a duplicate
    __table_args__ = (UniqueConstraint("player_id", "template_key", name="uq_messages_player_template"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    # GuardianElement of the sender; None = the communicator itself (e.g. "Energie laag!")
    guardian_element: Mapped[str | None] = mapped_column(String(8), nullable=True)
    # MessageKind
    kind: Mapped[str] = mapped_column(
        String(8), default=MessageKind.TEXT, server_default=MessageKind.TEXT.value
    )
    # For fixed messages, e.g. `onboarding_energy_low`
    template_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    text: Mapped[str] = mapped_column(Text)
    # 0-100: how much comes through; the frontend replaces the rest with ▒ (fixed places per message id)
    clarity: Mapped[int] = mapped_column(Integer, default=100, server_default="100")
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    player: Mapped["Player"] = relationship(back_populates="messages")
