"""What happened in the game, with its time (sprint 6b, 04-datamodel.md `game_events`).

Append only, never changed: the timeline of #12 draws the meters from it. Every change of the energy, a quest,
a message, a reveal, `device.mode` and every reset writes one, in the same transaction as the change
(app/services/game_events.py).
"""

from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class GameEventKind(StrEnum):
    ENERGY_CHANGED = "energy_changed"
    QUEST_OPENED = "quest_opened"
    QUEST_COMPLETED = "quest_completed"
    QUEST_PARTIAL = "quest_partial"
    QUEST_CANCELLED = "quest_cancelled"
    MESSAGE_RECEIVED = "message_received"
    GUARDIAN_REVEALED = "guardian_revealed"
    MODE_CHANGED = "mode_changed"
    ONBOARDING_RESET = "onboarding_reset"


class GameEvent(Base):
    __tablename__ = "game_events"
    __table_args__ = (Index("ix_game_events_player_occurred", "player_id", "occurred_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id", ondelete="CASCADE"))
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    kind: Mapped[str] = mapped_column(String(32))
    energy_before: Mapped[int | None] = mapped_column(Integer, nullable=True)
    energy_after: Mapped[int | None] = mapped_column(Integer, nullable=True)
    quest_id: Mapped[int | None] = mapped_column(ForeignKey("quests.id", ondelete="SET NULL"), nullable=True)
    outing_id: Mapped[int | None] = mapped_column(
        ForeignKey("outings.id", ondelete="SET NULL"), nullable=True
    )
    message_id: Mapped[int | None] = mapped_column(
        ForeignKey("messages.id", ondelete="SET NULL"), nullable=True
    )
    # E.g. {"mode": "connected", "device_id": "comm-1"} or {"guardian": "wind"}
    detail: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
