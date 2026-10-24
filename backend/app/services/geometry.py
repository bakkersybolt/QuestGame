"""Geometry of the play area boundary: a GeoJSON Polygon in WGS84 (`[lon, lat]`), checked with shapely.

The reasons in `ValueError` are Dutch: the endpoint passes them to the user in a 422.
"""

import math
from typing import Any

import numpy as np
import shapely
from shapely import Point, Polygon

# Largest play area that makes sense for children on foot
MAX_AREA_M2 = 25_000_000
EARTH_RADIUS_M = 6_371_008.8


def _outer_ring(boundary: dict[str, Any]) -> list[tuple[float, float]]:
    if boundary.get("type") != "Polygon":
        raise ValueError("De grens moet een veelhoek zijn")
    rings = boundary.get("coordinates") or []
    if len(rings) != 1:
        raise ValueError("De grens moet precies één rand hebben, zonder gaten")
    ring = [(float(lon), float(lat)) for lon, lat in rings[0]]
    for lon, lat in ring:
        if not (-180 <= lon <= 180 and -90 <= lat <= 90):
            raise ValueError("De grens heeft een punt buiten de wereldkaart")
    if len(set(ring)) < 3:
        raise ValueError("De grens moet minstens 3 verschillende punten hebben")
    return ring


def to_shape(boundary: dict[str, Any]) -> Polygon:
    """The boundary as a shapely Polygon (x = lon, y = lat). Raises ValueError if it has no usable ring."""
    return Polygon(_outer_ring(boundary))


def area_m2(polygon: Polygon) -> float:
    """Area in m², with a local equirectangular projection around the middle (fine for a few km)."""
    lat0 = math.radians(polygon.centroid.y)
    scale = math.pi / 180 * EARTH_RADIUS_M
    factors = np.array([scale * math.cos(lat0), scale])
    return shapely.transform(polygon, lambda coords: coords * factors).area


def validate_boundary(boundary: dict[str, Any]) -> dict[str, Any]:
    """The boundary as a clean GeoJSON Polygon (closed ring), or a ValueError with a Dutch reason."""
    polygon = to_shape(boundary)
    if not polygon.is_valid:
        raise ValueError("De grens snijdt zichzelf of heeft geen oppervlak")
    if area_m2(polygon) > MAX_AREA_M2:
        raise ValueError("Het speelveld is te groot (hooguit 25 km²)")
    ring = [[lon, lat] for lon, lat in polygon.exterior.coords]
    return {"type": "Polygon", "coordinates": [ring]}


def centroid(boundary: dict[str, Any]) -> tuple[float, float]:
    """The center of gravity as `(lat, lon)`."""
    point = to_shape(boundary).centroid
    return point.y, point.x


def contains(boundary: dict[str, Any], lat: float, lon: float) -> bool:
    """True if the point lies inside the boundary or on its edge (`covers`)."""
    return to_shape(boundary).covers(Point(lon, lat))
