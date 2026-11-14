"""Minute values per device (sprint 6b, 04-datamodel.md `sensor_minutes`), so long periods on #12 load fast.

Updated with every log chunk and rebuildable from `log_chunks` (app/services/sensor_minutes.py).
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SensorMinute(Base):
    __tablename__ = "sensor_minutes"
    __table_args__ = (UniqueConstraint("device_pk", "minute", name="uq_sensor_minutes_device_minute"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_pk: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"))
    # A whole UTC minute
    minute: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Seconds per activity {s, w, r}
    activity: Mapped[dict[str, int]] = mapped_column(JSON)
    steps: Mapped[int] = mapped_column(Integer)
    # Per log_keys key {avg, min, max}, or null when not measured
    values: Mapped[dict[str, Any]] = mapped_column(JSON)
    # With the active game settings
    outdoor_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    # {temp_c, humidity} from Open-Meteo, when known
    weather: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
