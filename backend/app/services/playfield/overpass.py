"""The OSM data around the base from Overpass (`out geom`), over `OVERPASS_URLS` with reserve servers.

Port of `build_query` and `fetch_osm` from `make_map.py`.
"""

import logging
import math
from typing import Any

import httpx

from app.core.config import settings
from app.services.http import ExternalServiceError
from app.services.playfield.projection import LatLon, LocalProjection

logger = logging.getLogger(__name__)

# Per server: a busy server first queues the query, then runs it (`[timeout:30]`)
TIMEOUT_S = 60.0
WAY_KEYS = [
    "building",
    "highway",
    "landuse",
    "natural",
    "waterway",
    "leisure",
    "barrier",
    "amenity",
    "man_made",
    "bridge",
]
NODE_KEYS = ["natural", "amenity", "leisure", "highway", "barrier", "tourism", "man_made"]


def query_radius(boundary: dict[str, Any], base: LatLon, radius_m: float) -> int:
    """`r * 1.4 + 10` with r the largest of the circle radius and the farthest polygon corner"""
    projection = LocalProjection(*base)
    farthest = max(
        (math.hypot(*projection.to_xy(lat, lon)) for lon, lat in boundary["coordinates"][0]), default=0.0
    )
    return int(max(radius_m, farthest) * 1.4 + 10)


def build_query(lat: float, lon: float, radius: int) -> str:
    """Overpass QL: everything around the base, plus the areas the base lies in (`is_in` + `pivot`)."""
    around = f"(around:{radius},{lat},{lon})"
    lines = [f"  way{around}[{key}];" for key in WAY_KEYS]
    lines.append(f'  relation{around}["type"="multipolygon"];')
    lines += [f"  node{around}[{key}];" for key in NODE_KEYS]
    return (
        "[out:json][timeout:30];\n"
        f"is_in({lat},{lon})->.surroundings;\n"
        "(\n" + "\n".join(lines) + "\n"
        "  way(pivot.surroundings);\n"
        '  relation(pivot.surroundings)["type"="multipolygon"];\n'
        ");\nout geom;"
    )


async def fetch_osm(client: httpx.AsyncClient, query: str) -> dict[str, Any]:
    """The Overpass answer from the first server that works; ExternalServiceError when all fail."""
    for url in settings.OVERPASS_URLS:
        try:
            response = await client.post(
                url,
                data={"data": query},
                headers={"User-Agent": settings.OSM_USER_AGENT},
                timeout=TIMEOUT_S,
            )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Overpass %s failed: %r", url, exc)
            continue
        if isinstance(data, dict) and isinstance(data.get("elements"), list):
            return data
        logger.warning("Overpass %s: answer without elements", url)
    raise ExternalServiceError("All Overpass servers failed")
