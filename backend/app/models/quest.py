"""A quest (opdracht) for the player; separate from chapters: the first one comes from the communicator.

At most one quest is `open` at a time. `chapter_id` follows with the chapters (sprint 8).
"""

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.player import Player


class QuestSource(StrEnum):
    ONBOARDING = "onboarding"
    CHAPTER = "chapter"
    FOLLOW_UP = "follow_up"
    # Given by the admin on #9 (POST /player/test-quest), e.g. go_to_place to try the compass
    TEST = "test"


class QuestStatus(StrEnum):
    """open -> completed | partial | cancelled; never back to open."""

    OPEN = "open"
    COMPLETED = "completed"
    PARTIAL = "partial"
    # Replaced by a test quest, or a test quest that the admin stopped
    CANCELLED = "cancelled"


class Quest(Base):
    __tablename__ = "quests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"), index=True)
    # QuestSource
    source: Mapped[str] = mapped_column(String(16))
    # A follow-up: the quest that was partly done
    parent_quest_id: Mapped[int | None] = mapped_column(
        ForeignKey("quests.id", ondelete="SET NULL"), nullable=True
    )
    # A key of the quest catalog (app/services/quest_catalog.py)
    quest_type: Mapped[str] = mapped_column(String(32))
    # Checked against the schema of the type, e.g. {"runs": 3, "seconds": 20}
    params: Mapped[dict[str, Any]] = mapped_column(JSON)
    place_id: Mapped[int | None] = mapped_column(ForeignKey("places.id", ondelete="SET NULL"), nullable=True)
    instruction: Mapped[str] = mapped_column(Text)
    # Energy when fully done; partly done: in proportion
    energy_reward: Mapped[int] = mapped_column(Integer)
    # QuestStatus
    status: Mapped[str] = mapped_column(
        String(16), default=QuestStatus.OPEN, server_default=QuestStatus.OPEN.value
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    player: Mapped["Player"] = relationship(back_populates="quests")
