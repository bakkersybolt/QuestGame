"""The proposal of targets (port of the selection at the end of `extract` in `make_map.py`).

1. Own targets first (priority 0), then OSM by priority and distance.
2. The same kind within 3 m is a duplicate; one target per OSM object.
3. At most 3 water targets and at most `max_targets` in total.
4. Only inside the polygon (the hard play boundary, shapely `covers`).
"""

import math
from typing import Any

from shapely import Point

from app.core.config import settings
from app.schemas.play_area import PlaceKind
from app.services.geometry import to_shape
from app.services.playfield.extract import Candidate
from app.services.playfield.projection import LocalProjection

DUPLICATE_DISTANCE_M = 3.0
MAX_WATER_TARGETS = 3


def propose_targets(
    candidates: list[Candidate],
    own: list[Candidate],
    boundary: dict[str, Any],
    projection: LocalProjection,
    max_targets: int | None = None,
) -> list[Candidate]:
    """The selected targets (own and OSM) sorted by distance. `candidates` and `own` are in meters around
    `projection`'s origin (the base); `boundary` is the GeoJSON polygon."""
    limit = settings.PLAYFIELD_MAX_TARGETS if max_targets is None else max_targets
    shape = to_shape(boundary)

    def inside(c: Candidate) -> bool:
        lat, lon = projection.to_latlon(c.x, c.y)
        return shape.covers(Point(lon, lat))

    pool = [c for c in [*own, *candidates] if inside(c)]
    chosen: list[Candidate] = []
    water = 0
    for c in sorted(pool, key=lambda c: (c.priority, c.distance)):
        if c.osm_id is not None and any(q.osm_id == c.osm_id for q in chosen):
            continue
        if any(q.kind == c.kind and math.hypot(q.x - c.x, q.y - c.y) < DUPLICATE_DISTANCE_M for q in chosen):
            continue
        if c.kind is PlaceKind.WATER:
            water += 1
            if water > MAX_WATER_TARGETS:
                continue
        chosen.append(c)
    chosen = chosen[:limit]
    chosen.sort(key=lambda c: c.distance)
    return chosen
