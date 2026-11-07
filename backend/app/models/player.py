"""The player (in the PoC exactly one) and what the console shows of him: guardians, meters, messages, quests.

Created at startup when missing (`ensure_player` in `app/services/player_setup.py`); linking a communicator
(first player login) fills the rest (`app/services/onboarding.py`).
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.device import Device
    from app.models.guardian import Guardian
    from app.models.message import Message
    from app.models.meter import Meter
    from app.models.quest import Quest

DEFAULT_PLAYER_NAME = "Speler"
# Communication energy (0-100) of a new or reset player
START_COMM_ENERGY = 5


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    # 6-14; Claude adapts the tone to it
    age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Communication energy 0-100
    comm_energy: Mapped[int] = mapped_column(Integer, default=START_COMM_ENERGY, server_default="5")
    # GuardianElement of the season on the day of linking (the buddy); None until the first link
    buddy_element: Mapped[str | None] = mapped_column(String(8), nullable=True)
    # First link with a communicator (stroom D, step 3); None = onboarding not done (yet, or after a reset)
    onboarded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # The ORM deletes the children itself (also on SQLite without foreign keys); the database cascades too
    guardians: Mapped[list["Guardian"]] = relationship(
        back_populates="player", cascade="all, delete-orphan", order_by="Guardian.id"
    )
    meters: Mapped[list["Meter"]] = relationship(
        back_populates="player", cascade="all, delete-orphan", order_by="Meter.id"
    )
    messages: Mapped[list["Message"]] = relationship(
        back_populates="player", cascade="all, delete-orphan", order_by="Message.id"
    )
    quests: Mapped[list["Quest"]] = relationship(
        back_populates="player", cascade="all, delete-orphan", order_by="Quest.id"
    )
    # Unlinked (player_id NULL), not deleted, when the player goes
    devices: Mapped[list["Device"]] = relationship(back_populates="player")
