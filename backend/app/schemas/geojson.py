"""GeoJSON geometries in WGS84. Positions are `[lon, lat]` (the order of GeoJSON, not of Leaflet)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Position = tuple[float, float]


class GeoJsonPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["Point"]
    coordinates: Position


class GeoJsonLineString(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["LineString"]
    coordinates: Annotated[list[Position], Field(min_length=2)]


class GeoJsonPolygon(BaseModel):
    """A GeoJSON `Polygon`: rings of `[lon, lat]` positions."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["Polygon"]
    coordinates: list[list[Position]]


GeoJsonGeometry = Annotated[GeoJsonPoint | GeoJsonLineString | GeoJsonPolygon, Field(discriminator="type")]
