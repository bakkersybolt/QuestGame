"""The play area and its places (`/api/v1/play-area`). Coordinates are WGS84 and never rounded."""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.json_schema import SkipJsonSchema


class PlaceKind(StrEnum):
    PLAYGROUND = "playground"
    BENCH = "bench"
    SQUARE = "square"
    PARK = "park"
    PITCH = "pitch"
    PICNIC_TABLE = "picnic_table"
    FOUNTAIN = "fountain"
    TREE = "tree"
    CUSTOM = "custom"


class PlaceSource(StrEnum):
    OSM = "osm"
    CUSTOM = "custom"


Name = Annotated[str, Field(min_length=1, max_length=100)]
Latitude = Annotated[float, Field(ge=-90, le=90)]
Longitude = Annotated[float, Field(ge=-180, le=180)]


class GeoJsonPolygon(BaseModel):
    """A GeoJSON `Polygon`: rings of `[lon, lat]` positions (the order of GeoJSON, not of Leaflet)."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["Polygon"]
    coordinates: list[list[tuple[float, float]]]


class PlaceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: PlaceKind
    lat: float
    lon: float
    source: PlaceSource
    osm_id: str | None
    enabled: bool


class PlayAreaRead(BaseModel):
    """`boundary` null: no boundary drawn yet; the center is then the default center."""

    id: int
    name: str
    boundary: GeoJsonPolygon | None
    center_lat: float
    center_lon: float
    # Sorted: enabled first, then by name (case-insensitive), then by id
    places: list[PlaceRead]


class PlayAreaUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    boundary: GeoJsonPolygon


class PlaceCreate(BaseModel):
    """An own place; `kind` and `source` are always `custom`."""

    model_config = ConfigDict(extra="forbid")

    name: Name
    lat: Latitude
    lon: Longitude


class PlaceUpdate(BaseModel):
    """Both fields optional; a left-out field stays as it is, an explicit null is refused (422)."""

    model_config = ConfigDict(extra="forbid")

    # None only as "left out": the schema does not offer null, and an explicit null fails the validator
    name: Name | SkipJsonSchema[None] = None
    enabled: bool | SkipJsonSchema[None] = None

    @field_validator("name", "enabled", mode="before")
    @classmethod
    def _no_null(cls, value: object) -> object:
        # Runs only for values that were sent; a left-out field keeps its default
        if value is None:
            raise ValueError("mag niet leeg zijn")
        return value


class FetchOsmResult(BaseModel):
    added: int
    # The complete new list, sorted like PlayAreaRead.places
    places: list[PlaceRead]


class GeocodeResult(BaseModel):
    display_name: str
    lat: float
    lon: float
