"""The game settings in versions (sprint 6b, 09-metingen.md): the chosen values per version.

The definitions (key, default, range, unit, group) live in the code (app/services/game_settings_defs.py); a
row only holds the chosen values. Without a row the defaults apply (version 0). A version is never changed or
deleted; exactly one is active. Restoring an old version makes a new one with its values.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

GAME_SETTINGS_NOTE_MAX = 200


class GameSettings(Base):
    __tablename__ = "game_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[int] = mapped_column(Integer, unique=True)
    # {key: value} for all settings; a missing key gets the default from the code
    values: Mapped[dict[str, Any]] = mapped_column(JSON)
    note: Mapped[str | None] = mapped_column(String(GAME_SETTINGS_NOTE_MAX), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
