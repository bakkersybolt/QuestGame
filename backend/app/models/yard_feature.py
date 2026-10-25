"""Yard features: parts from a fixed palette the admin puts on the aerial photo. They shape the drawing of
the game map; quest targets are `places`."""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, false, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.play_area import PlayArea


class YardFeature(Base):
    __tablename__ = "yard_features"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    play_area_id: Mapped[int] = mapped_column(ForeignKey("play_areas.id", ondelete="CASCADE"), index=True)
    # YardKind (app/schemas/yard_feature.py); each kind has a fixed geometry type (YARD_GEOMETRY)
    kind: Mapped[str] = mapped_column(String(32))
    # GeoJSON Point, LineString or Polygon (WGS84, [lon, lat])
    geometry: Mapped[dict[str, Any]] = mapped_column(JSON)
    label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Only for `tree`: crown radius in m (0.5-15)
    crown_radius_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    # "Nog controleren": uncertain, or a suggestion of the AI scan (sprint 3)
    needs_check: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # Locked: the outline can no longer be changed on the map (it can still be selected and unlocked)
    locked: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # YardSource: user (ai in sprint 3)
    source: Mapped[str] = mapped_column(String(8), default="user", server_default="user")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    play_area: Mapped["PlayArea"] = relationship(back_populates="yard_features")
