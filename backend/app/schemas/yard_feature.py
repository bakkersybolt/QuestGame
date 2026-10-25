"""Yard features (`/api/v1/play-area/yard-features`): palette parts with a fixed geometry type."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.json_schema import SkipJsonSchema

from app.schemas.geojson import GeoJsonGeometry, GeoJsonLineString, GeoJsonPoint, GeoJsonPolygon

__all__ = ["GeoJsonLineString", "GeoJsonPoint", "GeoJsonPolygon"]


class YardKind(StrEnum):
    TREE = "tree"
    TREE_BELT = "tree_belt"
    LAWN = "lawn"
    PAVED = "paved"
    GARDEN = "garden"
    WATER = "water"
    PLAYGROUND = "playground"
    SAND = "sand"
    SHED = "shed"
    PATH = "path"
    HEDGE = "hedge"
    FENCE = "fence"
    WALL = "wall"
    DITCH = "ditch"
    STREAM = "stream"


class YardSource(StrEnum):
    USER = "user"


GeometryType = Literal["Point", "LineString", "Polygon"]

YARD_GEOMETRY: dict[YardKind, GeometryType] = {
    YardKind.TREE: "Point",
    YardKind.TREE_BELT: "Polygon",
    YardKind.LAWN: "Polygon",
    YardKind.PAVED: "Polygon",
    YardKind.GARDEN: "Polygon",
    YardKind.WATER: "Polygon",
    YardKind.PLAYGROUND: "Polygon",
    YardKind.SAND: "Polygon",
    YardKind.SHED: "Polygon",
    YardKind.PATH: "LineString",
    YardKind.HEDGE: "LineString",
    YardKind.FENCE: "LineString",
    YardKind.WALL: "LineString",
    YardKind.DITCH: "LineString",
    YardKind.STREAM: "LineString",
}

DEFAULT_CROWN_RADIUS_M = 2.5
CrownRadius = Annotated[float, Field(ge=0.5, le=15)]
Label = Annotated[str, Field(min_length=1, max_length=100)]


def check_kind_geometry(kind: YardKind, geometry_type: str, crown_radius_m: float | None) -> None:
    """ValueError when the geometry does not fit the kind, or a crown radius is given for a non-tree."""
    if YARD_GEOMETRY[kind] != geometry_type:
        raise ValueError(f"{kind.value} hoort een {YARD_GEOMETRY[kind]} te zijn")
    if crown_radius_m is not None and kind is not YardKind.TREE:
        raise ValueError("alleen een boom heeft een kroonstraal")


class YardFeatureRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: YardKind
    geometry: GeoJsonGeometry
    label: str | None
    # Only for a tree (default 2.5); null for the other kinds
    crown_radius_m: float | None
    needs_check: bool
    # Locked on the map: shape and position cannot be edited until it is unlocked
    locked: bool
    source: YardSource


class YardFeatureCreate(BaseModel):
    """The geometry type must fit `kind` (`YARD_GEOMETRY`); `crown_radius_m` only for `tree` (default 2.5)."""

    model_config = ConfigDict(extra="forbid")

    kind: YardKind
    geometry: GeoJsonGeometry
    label: Label | None = None
    crown_radius_m: CrownRadius | None = None
    needs_check: bool = False
    locked: bool = False

    @model_validator(mode="after")
    def _fits_kind(self) -> "YardFeatureCreate":
        check_kind_geometry(self.kind, self.geometry.type, self.crown_radius_m)
        return self


class YardFeatureUpdate(BaseModel):
    """PATCH semantics: left out = unchanged; `label: null` clears the label; `crown_radius_m: null` = the
    default 2.5 (only for a tree); `geometry` replaces the whole geometry. A `kind` with another geometry type
    needs a new `geometry` (checked by the service against the stored feature)."""

    model_config = ConfigDict(extra="forbid")

    kind: YardKind | SkipJsonSchema[None] = None
    geometry: GeoJsonGeometry | SkipJsonSchema[None] = None
    label: Label | None = None
    crown_radius_m: CrownRadius | None = None
    needs_check: bool | SkipJsonSchema[None] = None
    locked: bool | SkipJsonSchema[None] = None

    @field_validator("kind", "geometry", "needs_check", "locked", mode="before")
    @classmethod
    def _no_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("mag niet leeg zijn")
        return value

    @model_validator(mode="after")
    def _fits_kind(self) -> "YardFeatureUpdate":
        if self.kind is not None and self.geometry is not None:
            check_kind_geometry(self.kind, self.geometry.type, self.crown_radius_m)
        return self
