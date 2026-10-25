"""Local projection, distance and direction, and the circle around the base. Pure functions, no I/O.

Port of `Proj` and `bearing_label` from `.docs/game-design/brainstorm/map-creator/make_map.py`:
meters relative to an origin, x to the east and y to the **south** (SVG coordinates).
Accurate enough for a few hundred meters.
"""

import math

from app.schemas.play_area import CircleZone, CompassDirection

LatLon = tuple[float, float]

# Meters per degree (as in the prototype); longitude is scaled by cos(lat0)
METERS_PER_DEG_LON_AT_EQUATOR = 111320.0
METERS_PER_DEG_LAT = 110540.0

DIRECTIONS = [
    CompassDirection.N,
    CompassDirection.NE,
    CompassDirection.E,
    CompassDirection.SE,
    CompassDirection.S,
    CompassDirection.SW,
    CompassDirection.W,
    CompassDirection.NW,
]


class LocalProjection:
    """Meters relative to `(lat0, lon0)`: x east, y south."""

    def __init__(self, lat0: float, lon0: float) -> None:
        self.lat0 = lat0
        self.lon0 = lon0
        self.kx = METERS_PER_DEG_LON_AT_EQUATOR * math.cos(math.radians(lat0))
        self.ky = METERS_PER_DEG_LAT

    def to_xy(self, lat: float, lon: float) -> tuple[float, float]:
        return ((lon - self.lon0) * self.kx, -(lat - self.lat0) * self.ky)

    def to_latlon(self, x: float, y: float) -> LatLon:
        return (self.lat0 - y / self.ky, self.lon0 + x / self.kx)


def bearing_from_xy(x: float, y: float) -> tuple[int, CompassDirection]:
    """Whole degrees clockwise from north (0-359) and the 45-degree sector (N = -22.5 .. 22.5)."""
    deg = (math.degrees(math.atan2(x, -y)) + 360) % 360
    direction = DIRECTIONS[int((deg + 22.5) // 45) % 8]
    return round(deg) % 360, direction


def distance_and_bearing(base: LatLon, point: LatLon) -> tuple[float, int, CompassDirection]:
    """`(distance_m (1 decimal), bearing_deg, direction)` from `base` to `point` (`(lat, lon)`)."""
    x, y = LocalProjection(*base).to_xy(*point)
    bearing_deg, direction = bearing_from_xy(x, y)
    return round(math.hypot(x, y), 1), bearing_deg, direction


def circle_polygon(center: LatLon, radius_m: float, n: int = 64) -> dict:
    """The circle as a closed GeoJSON Polygon (`[lon, lat]`) with `n` points, starting due north."""
    projection = LocalProjection(*center)
    ring: list[list[float]] = []
    for i in range(n):
        angle = 2 * math.pi * i / n
        lat, lon = projection.to_latlon(radius_m * math.sin(angle), -radius_m * math.cos(angle))
        ring.append([lon, lat])
    ring.append(list(ring[0]))
    return {"type": "Polygon", "coordinates": [ring]}


def circle_zone(distance_m: float, radius_m: float, margin_m: float) -> CircleZone:
    """`inside` if d <= r - margin, `warning` if r - margin < d <= r, `outside` if d > r."""
    if distance_m <= radius_m - margin_m:
        return CircleZone.INSIDE
    if distance_m <= radius_m:
        return CircleZone.WARNING
    return CircleZone.OUTSIDE
