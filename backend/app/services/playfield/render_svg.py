"""The game map as a sketch-style SVG (port of `render_svg` from `make_map.py`).

Differences with the prototype: the dark mask lies outside the **polygon** (evenodd: rectangle + polygon), the
circle with the orange warning ring and the red ring is drawn around the **base**, the attribution is a
`<text>` on the map, no emoji and no external fonts (a generic font stack). A road name is never placed on a
neighbour's building, and buildings that are not the base never get a label.
"""

import math
from dataclasses import dataclass, field
from html import escape

from app.services.playfield.classify import AREA_STYLES
from app.services.playfield.extract import MapLayers
from app.services.playfield.geometry import XY, bbox, centroid

ATTRIBUTION = "© OpenStreetMap-bijdragers (ODbL)"
FONT_STACK = "'Trebuchet MS',Verdana,Arial,sans-serif"
# The view: the circle radius times this, or the polygon plus a margin when that is larger
VIEW_FACTOR = 1.32
VIEW_MARGIN_M = 4.0
MIN_ROAD_LABEL_SEGMENT_M = 12


@dataclass
class MapTarget:
    number: int
    x: float
    y: float


@dataclass
class MapView:
    """What the map shows besides the layers; all in meters around the base (x east, y south)."""

    radius_m: float
    warning_radius_m: float
    boundary: list[XY]
    label: str
    targets: list[MapTarget] = field(default_factory=list)
    # The text for screen readers; None = "Game-map rond <label>" (the label is the address for the admin)
    aria_label: str | None = None


def fmt(v: float) -> str:
    text = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def path_d(coords: list[XY], close: bool = False) -> str:
    if not coords:
        return ""
    d = "M" + " L".join(f"{fmt(x)},{fmt(y)}" for x, y in coords)
    return d + (" Z" if close else "")


DEFS = """<defs>
  <filter id="schets" x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency="0.09" numOctaves="2" seed="7" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="0.9" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="papier"><feTurbulence type="fractalNoise" baseFrequency="0.6" numOctaves="3" seed="3"/>
    <feColorMatrix values="0 0 0 0 0.35  0 0 0 0 0.3  0 0 0 0 0.2  0 0 0 0.08 0"/></filter>
  <pattern id="arcering" width="3" height="3" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="3" stroke="#3b2f2a" stroke-width="0.5" stroke-opacity="0.35"/>
  </pattern>
  <pattern id="kruinen" width="7" height="7" patternUnits="userSpaceOnUse">
    <circle cx="2" cy="2" r="2.1" fill="#4f8a3d" fill-opacity="0.75"/>
    <circle cx="5.6" cy="5.4" r="1.8" fill="#5f9a48" fill-opacity="0.75"/>
  </pattern>
  <radialGradient id="boomkruin" cx="40%" cy="35%" r="70%">
    <stop offset="0" stop-color="#7fbf5a"/><stop offset="1" stop-color="#3f7d34"/>
  </radialGradient>
</defs>"""


def half_size(view: MapView) -> float:
    extent = max((max(abs(x), abs(y)) for x, y in view.boundary), default=0.0)
    return max(view.radius_m * VIEW_FACTOR, extent + VIEW_MARGIN_M)


def _road_labels(layers: MapLayers, h: float) -> list[str]:
    blocked = [bbox(b.ring) for b in layers.buildings if not b.base]

    def on_building(x: float, y: float) -> bool:
        return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in blocked)

    out: list[str] = []
    done: set[str] = set()
    for road in sorted(layers.roads, key=lambda r: -len(r.coords)):
        if not road.name or road.name in done:
            continue
        best: tuple[float, float, float, float] | None = None
        for (x1, y1), (x2, y2) in zip(road.coords, road.coords[1:], strict=False):
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            if abs(mx) > h * 0.9 or abs(my) > h * 0.9 or on_building(mx, my):
                continue
            length = math.hypot(x2 - x1, y2 - y1)
            if best is None or length > best[0]:
                best = (length, mx, my, math.degrees(math.atan2(y2 - y1, x2 - x1)))
        if best is None or best[0] <= MIN_ROAD_LABEL_SEGMENT_M:
            continue
        _, mx, my, angle = best
        if angle > 90:
            angle -= 180
        if angle < -90:
            angle += 180
        done.add(road.name)
        out.append(
            f'<text x="{fmt(mx)}" y="{fmt(my)}" transform="rotate({fmt(angle)} {fmt(mx)} {fmt(my)})" '
            f'font-size="2.6" fill="#6b5a4a" text-anchor="middle" dominant-baseline="central" '
            f'letter-spacing="0.3">{escape(road.name)}</text>'
        )
    return out


def render_svg(layers: MapLayers, view: MapView) -> str:
    h = half_size(view)
    radius, warn = view.radius_m, view.warning_radius_m
    s: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{fmt(-h)} {fmt(-h)} {fmt(2 * h)} {fmt(2 * h)}" '
        f'role="img" aria-label="{escape(view.aria_label or f"Game-map rond {view.label}")}" '
        f'style="font-family:{FONT_STACK}">',
        DEFS,
        f'<rect x="{fmt(-h)}" y="{fmt(-h)}" width="{fmt(2 * h)}" height="{fmt(2 * h)}" fill="#dfe8bf"/>',
        '<g filter="url(#schets)">',
    ]
    for area in layers.areas:
        fill, stroke, _ = AREA_STYLES[area.cls]
        d = " ".join(path_d(r, True) for r in area.rings)
        s.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="0.5"/>')
        if area.cls in ("wood", "tree_belt"):
            s.append(f'<path d="{d}" fill="url(#kruinen)" fill-rule="evenodd"/>')
    line = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    for w in layers.waterlines:
        s.append(
            f'<path d="{path_d(w.coords)}" {line} stroke="#5fa9cf" stroke-width="{fmt(w.width + 0.8)}"/>'
        )
        s.append(f'<path d="{path_d(w.coords)}" {line} stroke="#8fcbe8" stroke-width="{fmt(w.width)}"/>')
    for b in layers.barriers:
        d = path_d(b.coords)
        if b.kind == "hedge":
            s.append(
                f'<path d="{d}" fill="none" stroke="#5e9a45" stroke-width="1.6" stroke-linecap="round"/>'
            )
        elif b.kind == "fence":
            s.append(
                f'<path d="{d}" fill="none" stroke="#8a6a48" stroke-width="0.35" stroke-dasharray="1.2 0.6"/>'
            )
        else:
            s.append(f'<path d="{d}" fill="none" stroke="#9a8f86" stroke-width="0.6"/>')
    for r in layers.roads:
        s.append(f'<path d="{path_d(r.coords)}" {line} stroke="#a8998a" stroke-width="{fmt(r.width + 1)}"/>')
    for r in layers.roads:
        s.append(f'<path d="{path_d(r.coords)}" {line} stroke="#f6f1e4" stroke-width="{fmt(r.width)}"/>')
    for p in layers.paths:
        s.append(
            f'<path d="{path_d(p.coords)}" fill="none" stroke="#b07d4f" stroke-width="0.7" '
            f'stroke-dasharray="1.6 1" stroke-linecap="round"/>'
        )
    for b in layers.buildings:
        shadow = [(x + 0.8, y + 0.8) for x, y in b.ring]
        s.append(f'<path d="{path_d(shadow, True)}" fill="#3b2f2a" fill-opacity="0.25"/>')
        fill = "#e8733a" if b.base else ("#f0a679" if b.own else "#c9b8a6")
        stroke = "#9c4318" if b.base else ("#b8612f" if b.own else "#8f7c6a")
        s.append(f'<path d="{path_d(b.ring, True)}" fill="{fill}" stroke="{stroke}" stroke-width="0.4"/>')
    s.append("</g>")
    for t in layers.trees:
        s.append(
            f'<circle cx="{fmt(t.x + 0.6)}" cy="{fmt(t.y + 0.7)}" r="{fmt(t.r)}" fill="#3b2f2a" '
            f'fill-opacity="0.2"/>'
            f'<circle cx="{fmt(t.x)}" cy="{fmt(t.y)}" r="{fmt(t.r)}" fill="url(#boomkruin)" stroke="#2f5e27" '
            f'stroke-width="0.3"/>'
        )
    s += _road_labels(layers, h)
    # Outside the polygon: darkened and hatched
    mask = f"M{fmt(-h)},{fmt(-h)} H{fmt(h)} V{fmt(h)} H{fmt(-h)} Z {path_d(view.boundary, True)}"
    s.append(f'<path d="{mask}" fill="#2a2320" fill-opacity="0.45" fill-rule="evenodd"/>')
    s.append(f'<path d="{mask}" fill="url(#arcering)" fill-rule="evenodd"/>')
    s.append(f'<path d="{path_d(view.boundary, True)}" fill="none" stroke="#2a2320" stroke-width="0.5"/>')
    # The circle around the base: warning ring and boundary
    s.append(
        f'<circle r="{fmt(warn)}" fill="none" stroke="#f0a020" stroke-width="0.6" stroke-dasharray="2 1.4"/>'
    )
    s.append(
        f'<circle r="{fmt(radius)}" fill="none" stroke="#d6332a" stroke-width="1.1" '
        f'stroke-dasharray="3 1.5"/>'
    )
    s.append(
        f'<text x="0" y="{fmt(-radius - 1.8)}" font-size="2.6" font-weight="700" fill="#ffd9cc" '
        f'text-anchor="middle">GRENS · {radius:g} m</text>'
    )
    base = layers.base_building
    bx, by = centroid(base.ring) if base else (0.0, 0.0)
    s.append(
        f'<g transform="translate({fmt(bx)} {fmt(by)})">'
        f'<circle r="3.4" fill="#fff6e8" stroke="#9c4318" stroke-width="0.6"/>'
        f'<path d="M0,-2.2 L0.65,-0.7 2.2,-0.6 1,0.4 1.4,2 0,1.1 -1.4,2 -1,0.4 -2.2,-0.6 -0.65,-0.7 Z" '
        f'fill="#e8733a"/>'
        f'<text y="6.2" font-size="2.6" font-weight="700" fill="#5a2a10" text-anchor="middle" '
        f'stroke="#fff6e8" stroke-width="0.6" paint-order="stroke">BASIS</text></g>'
    )
    for t in view.targets:
        s.append(
            f'<g transform="translate({fmt(t.x)} {fmt(t.y)})">'
            f'<circle r="2" fill="#2d4a7a" stroke="#fff" stroke-width="0.45"/>'
            f'<text font-size="2.2" font-weight="700" fill="#fff" text-anchor="middle" '
            f'dominant-baseline="central">{t.number}</text></g>'
        )
    cx, cy = h - 8, -h + 9
    s.append(
        f'<g transform="translate({fmt(cx)} {fmt(cy)})">'
        f'<circle r="5.5" fill="#fff6e8" fill-opacity="0.9" stroke="#3b2f2a" stroke-width="0.3"/>'
        f'<path d="M0,-4.4 L1.4,0 0,-0.8 -1.4,0 Z" fill="#d6332a"/>'
        f'<path d="M0,4.4 L1.4,0 0,0.8 -1.4,0 Z" fill="#3b2f2a"/>'
        f'<text y="-6.4" font-size="2.4" font-weight="700" fill="#fff6e8" text-anchor="middle">N</text></g>'
    )
    sx, sy = -h + 4, h - 5
    s.append(
        f'<g transform="translate({fmt(sx)} {fmt(sy)})">'
        f'<rect x="-1.5" y="-4.2" width="23" height="6" rx="1" fill="#fff6e8" fill-opacity="0.9"/>'
        f'<rect width="10" height="1" fill="#3b2f2a"/>'
        f'<rect x="10" width="10" height="1" fill="#fff" stroke="#3b2f2a" stroke-width="0.2"/>'
        f'<text y="-1.2" font-size="2.2" fill="#3b2f2a">0</text>'
        f'<text x="10" y="-1.2" font-size="2.2" fill="#3b2f2a" text-anchor="middle">10</text>'
        f'<text x="20" y="-1.2" font-size="2.2" fill="#3b2f2a" text-anchor="middle">20 m</text></g>'
    )
    s.append(
        f'<text x="{fmt(h - 1.5)}" y="{fmt(h - 1.5)}" font-size="1.8" fill="#fff6e8" text-anchor="end" '
        f'stroke="#2a2320" stroke-width="0.4" paint-order="stroke">{escape(ATTRIBUTION)}</text>'
    )
    s.append(
        f'<rect x="{fmt(-h)}" y="{fmt(-h)}" width="{fmt(2 * h)}" height="{fmt(2 * h)}" filter="url(#papier)" '
        f'pointer-events="none"/>'
    )
    s.append("</svg>")
    return "\n".join(s)
