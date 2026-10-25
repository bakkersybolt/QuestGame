"""The play area (there is exactly one) and its targets (places), from OpenStreetMap or added by hand."""

from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.yard_feature import YardFeature


class PlayArea(Base):
    __tablename__ = "play_areas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    # GeoJSON Polygon (WGS84, [lon, lat]); null = no boundary drawn yet (deviation from the data model)
    boundary: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    center_lat: Mapped[float] = mapped_column(Float)
    center_lon: Mapped[float] = mapped_column(Float)
    # The chosen address (display name from PDOK or Nominatim)
    address: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # The base: center of the circle; null = the centroid of the boundary
    base_lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    base_lon: Mapped[float | None] = mapped_column(Float, nullable=True)
    # The circle (measuring boundary for the controller): radius 20-150 m, warning zone inside it
    radius_m: Mapped[float] = mapped_column(Float, default=50, server_default="50")
    warning_margin_m: Mapped[float] = mapped_column(Float, default=10, server_default="10")
    # The processed OSM layer in WGS84 (buildings, areas, roads, ...), base building marked
    map_layers: Mapped[dict[str, Any] | None] = mapped_column(JSON(none_as_null=True), nullable=True)
    osm_fetched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # The ORM deletes the places itself (also on SQLite without foreign keys); the database cascades as well
    places: Mapped[list["Place"]] = relationship(back_populates="play_area", cascade="all, delete-orphan")
    yard_features: Mapped[list["YardFeature"]] = relationship(
        back_populates="play_area", cascade="all, delete-orphan", order_by="YardFeature.id"
    )


class Place(Base):
    __tablename__ = "places"
    # NULL does not count as a duplicate (Postgres and SQLite), so own places without osm_id are fine
    __table_args__ = (UniqueConstraint("play_area_id", "osm_id", name="uq_places_play_area_osm_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    play_area_id: Mapped[int] = mapped_column(ForeignKey("play_areas.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    # PlaceKind (app/schemas/play_area.py)
    kind: Mapped[str] = mapped_column(String(32))
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    # PlaceSource: osm | custom
    source: Mapped[str] = mapped_column(String(8))
    # "<type>/<id>", e.g. "node/123"; only for places from OpenStreetMap
    osm_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    # An OSM target the admin renamed, moved or changed kind of; "Voorstel maken" leaves it alone
    user_edited: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # A deleted OSM target: kept so a new proposal does not bring it back; never in the lists
    dismissed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    play_area: Mapped[PlayArea] = relationship(back_populates="places")
