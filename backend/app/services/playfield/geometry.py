"""Plane geometry in local meters (x east, y south): rings, nearest points and centroids. Pure functions.

Port of `join_rings`, `point_in_ring`, `nearest_point` and `centroid` from `make_map.py`.
"""

import math

XY = tuple[float, float]

# Two way ends closer than this (in the unit of the input) are the same node
JOIN_TOLERANCE = 1e-6
# A way whose first and last point are closer than this (meters) is closed
CLOSED_TOLERANCE_M = 0.01


def _same(a: XY, b: XY) -> bool:
    return abs(a[0] - b[0]) < JOIN_TOLERANCE and abs(a[1] - b[1]) < JOIN_TOLERANCE


def join_rings(parts: list[list[XY]]) -> list[list[XY]]:
    """Glue loose way pieces of a multipolygon together into rings (open leftovers stay as they are)."""
    pending = [list(p) for p in parts if len(p) >= 2]
    rings: list[list[XY]] = []
    while pending:
        ring = pending.pop(0)
        changed = True
        while not _same(ring[0], ring[-1]) and changed:
            changed = False
            for i, part in enumerate(pending):
                if _same(ring[-1], part[0]):
                    ring += part[1:]
                elif _same(ring[-1], part[-1]):
                    ring += part[::-1][1:]
                elif _same(ring[0], part[-1]):
                    ring = part[:-1] + ring
                elif _same(ring[0], part[0]):
                    ring = part[::-1][:-1] + ring
                else:
                    continue
                pending.pop(i)
                changed = True
                break
        rings.append(ring)
    return rings


def is_closed(coords: list[XY]) -> bool:
    """A way with more than 3 points whose ends meet (as in the prototype)."""
    return len(coords) > 3 and math.dist(coords[0], coords[-1]) < CLOSED_TOLERANCE_M


def point_in_ring(point: XY, ring: list[XY]) -> bool:
    """Even-odd test; a point exactly on the edge may fall either way."""
    x, y = point
    inside = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


def nearest_point(coords: list[XY], target: XY = (0.0, 0.0)) -> tuple[XY, float]:
    """The nearest point on a line or ring (also between the nodes) and its distance to `target`."""
    best: XY = coords[0]
    best_d = math.inf
    tx, ty = target
    segments = list(zip(coords, coords[1:], strict=False)) or [(coords[0], coords[0])]
    for (x1, y1), (x2, y2) in segments:
        dx, dy = x2 - x1, y2 - y1
        length2 = dx * dx + dy * dy
        t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((tx - x1) * dx + (ty - y1) * dy) / length2))
        px, py = x1 + t * dx, y1 + t * dy
        d = math.hypot(px - tx, py - ty)
        if d < best_d:
            best, best_d = (px, py), d
    return best, best_d


def centroid(ring: list[XY]) -> XY:
    """The mean of the points (as in the prototype; good enough for a marker)."""
    return (sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring))


def bbox(ring: list[XY]) -> tuple[float, float, float, float]:
    """`(min_x, min_y, max_x, max_y)`."""
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)
