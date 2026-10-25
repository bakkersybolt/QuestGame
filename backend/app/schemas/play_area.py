"""The play area, its targets (places) and the map (`/api/v1/play-area`). WGS84, never rounded."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.json_schema import SkipJsonSchema

from app.schemas.geojson import GeoJsonPolygon
from app.schemas.yard_feature import YardFeatureRead

__all__ = ["GeoJsonPolygon"]  # re-exported: imported from here since sprint 1


class PlaceKind(StrEnum):
    PLAYGROUND = "playground"
    BENCH = "bench"
    SQUARE = "square"
    PARK = "park"
    PITCH = "pitch"
    PICNIC_TABLE = "picnic_table"
    FOUNTAIN = "fountain"
    TREE = "tree"
    WATER = "water"
    BRIDGE = "bridge"
    GATE = "gate"
    STILE = "stile"
    POST_BOX = "post_box"
    INFO_BOARD = "info_board"
    WASTE_BASKET = "waste_basket"
    STREET_LAMP = "street_lamp"
    FLAGPOLE = "flagpole"
    SHED = "shed"
    LAWN = "lawn"
    YARD = "yard"
    PATH = "path"
    CUSTOM = "custom"


class PlaceSource(StrEnum):
    OSM = "osm"
    CUSTOM = "custom"


class CompassDirection(StrEnum):
    """Direction from the base in sectors of 45 degrees; N runs from -22.5 to 22.5. The frontend translates
    (`NE` -> "NO")."""

    N = "N"
    NE = "NE"
    E = "E"
    SE = "SE"
    S = "S"
    SW = "SW"
    W = "W"
    NW = "NW"


class CircleZone(StrEnum):
    """Where a point lies relative to the circle: `inside` (d <= r - margin), `warning` (r - margin < d <= r),
    `outside` (d > r)."""

    INSIDE = "inside"
    WARNING = "warning"
    OUTSIDE = "outside"


Name = Annotated[str, Field(min_length=1, max_length=100)]
Latitude = Annotated[float, Field(ge=-90, le=90)]
Longitude = Annotated[float, Field(ge=-180, le=180)]


class PlaceRead(BaseModel):
    """A target. Dismissed targets are never returned. `number`, `distance_m`, `direction` and
    `bearing_deg` are computed from the base when reading (shared display rules, sprint 2 build plan)."""

    id: int
    name: str
    kind: PlaceKind
    lat: float
    lon: float
    source: PlaceSource
    osm_id: str | None
    enabled: bool
    user_edited: bool
    # 1, 2, ... by distance (equal distance by id); only enabled targets, null when off or unknown
    number: int | None
    # Meters from the base, rounded to 1 decimal
    distance_m: float
    direction: CompassDirection
    # 0-359, whole degrees, clockwise from north
    bearing_deg: int


class BasePoint(BaseModel):
    """The base: `base_lat`/`base_lon`, or the centroid of the boundary when those are empty (or the center
    when there is no boundary). `found`: the last map refresh found the base building in OpenStreetMap."""

    lat: float
    lon: float
    found: bool


class PlayAreaRead(BaseModel):
    """`boundary` null: no boundary drawn yet; the center is then the default center."""

    id: int
    name: str
    boundary: GeoJsonPolygon | None
    center_lat: float
    center_lon: float
    address: str | None
    base: BasePoint
    radius_m: float
    warning_margin_m: float
    # radius_m - warning_margin_m: from here on the controller warns
    warning_radius_m: float
    # A map refresh stored the OSM layer (the map can be drawn without network)
    has_map_layers: bool
    osm_fetched_at: datetime | None
    # Sorted: enabled targets by number, then the disabled ones by distance (then id)
    places: list[PlaceRead]
    yard_features: list[YardFeatureRead]


RadiusM = Annotated[float, Field(ge=20, le=150)]


class PlayAreaUpdate(BaseModel):
    """PATCH semantics: a left-out field stays as it is. `boundary`, `name`, `radius_m` and `warning_margin_m`
    may not be null. `base_lat`/`base_lon` only together; both null = clear the base (the centroid applies).
    `0 < warning_margin_m < radius_m` is checked against the stored values by the service (422)."""

    model_config = ConfigDict(extra="forbid")

    name: Name | SkipJsonSchema[None] = None
    boundary: GeoJsonPolygon | SkipJsonSchema[None] = None
    address: Annotated[str, Field(max_length=200)] | None = None
    base_lat: Latitude | None = None
    base_lon: Longitude | None = None
    radius_m: RadiusM | SkipJsonSchema[None] = None
    warning_margin_m: Annotated[float, Field(gt=0, lt=150)] | SkipJsonSchema[None] = None

    @field_validator("name", "boundary", "radius_m", "warning_margin_m", mode="before")
    @classmethod
    def _no_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("mag niet leeg zijn")
        return value

    @model_validator(mode="after")
    def _base_together(self) -> "PlayAreaUpdate":
        sent = {"base_lat", "base_lon"} & self.model_fields_set
        if len(sent) == 1 or (sent and (self.base_lat is None) != (self.base_lon is None)):
            raise ValueError("base_lat en base_lon horen bij elkaar")
        if (
            self.radius_m is not None
            and self.warning_margin_m is not None
            and self.warning_margin_m >= self.radius_m
        ):
            raise ValueError("de waarschuwingsmarge moet kleiner zijn dan de straal")
        return self


class PlaceCreate(BaseModel):
    """An own place; `kind` and `source` are always `custom`."""

    model_config = ConfigDict(extra="forbid")

    name: Name
    lat: Latitude
    lon: Longitude


class PlaceUpdate(BaseModel):
    """All fields optional; a left-out field stays as it is, an explicit null is refused (422). `lat` and
    `lon` only together (moving). `name`, `kind` or a move on an OSM target sets `user_edited`."""

    model_config = ConfigDict(extra="forbid")

    # None only as "left out": the schema does not offer null, and an explicit null fails the validator
    name: Name | SkipJsonSchema[None] = None
    enabled: bool | SkipJsonSchema[None] = None
    kind: PlaceKind | SkipJsonSchema[None] = None
    lat: Latitude | SkipJsonSchema[None] = None
    lon: Longitude | SkipJsonSchema[None] = None

    @field_validator("name", "enabled", "kind", "lat", "lon", mode="before")
    @classmethod
    def _no_null(cls, value: object) -> object:
        # Runs only for values that were sent; a left-out field keeps its default
        if value is None:
            raise ValueError("mag niet leeg zijn")
        return value

    @model_validator(mode="after")
    def _position_together(self) -> "PlaceUpdate":
        if len({"lat", "lon"} & self.model_fields_set) == 1:
            raise ValueError("lat en lon horen bij elkaar")
        return self


class FetchOsmResult(BaseModel):
    added: int
    # The complete new list, sorted like PlayAreaRead.places
    places: list[PlaceRead]


class GeocodeResult(BaseModel):
    display_name: str
    lat: float
    lon: float


class MapRefreshResult(BaseModel):
    """`POST /play-area/map/refresh` ("Voorstel maken")."""

    # New OSM targets, OSM targets that got a new position/name/kind, and edited targets left alone
    added: int
    updated: int
    kept_edited: int
    # The base building was found in OpenStreetMap
    base_found: bool
    # Number of objects per layer of the stored OSM layer, e.g. {"buildings": 5, "roads": 1}
    layer_counts: dict[str, int]
