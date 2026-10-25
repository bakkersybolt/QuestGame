"""`GET /play-area/playfield.json`: the play field for the AI, export and later the controller.

The format of the brainstorm (`.docs/game-design/brainstorm/map-creator/speelveld/playfield.json`)
with English kinds and directions, plus the polygon (`boundary_polygon`) and the circle (`circle`).
Targets carry kind, name, distance and direction; Claude later gets those, never the coordinates (design 08).
"""

from pydantic import BaseModel

from app.schemas.geojson import GeoJsonPolygon
from app.schemas.play_area import CompassDirection, PlaceKind, PlaceSource


class LatLon(BaseModel):
    lat: float
    lon: float


class PlayfieldCircle(BaseModel):
    """The measuring boundary around the base."""

    center: LatLon
    radius_m: float
    warning_radius_m: float


class PlayfieldCounts(BaseModel):
    buildings: int
    roads: int
    paths: int
    waterways: int
    trees: int


class PlayfieldTarget(BaseModel):
    """An enabled target; `id` is its number on the map (1 = nearest)."""

    id: int
    place_id: int
    kind: PlaceKind
    label: str
    lat: float
    lon: float
    distance_m: float
    direction: CompassDirection
    bearing_deg: int
    source: PlaceSource
    osm_id: str | None


class Playfield(BaseModel):
    address: str | None
    # The base (center of the circle), as in the brainstorm
    center: LatLon
    radius_m: float
    warning_radius_m: float
    # The circle as a polygon (as `boundary` in the brainstorm)
    boundary: GeoJsonPolygon
    # The hard play boundary: no target lies outside it
    boundary_polygon: GeoJsonPolygon
    circle: PlayfieldCircle
    base_building_found: bool
    counts: PlayfieldCounts
    pois: list[PlayfieldTarget]
    # ISO date of generation
    generated: str
    attribution: str
