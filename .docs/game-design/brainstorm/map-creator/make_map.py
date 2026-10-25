#!/usr/bin/env python3
"""
make_map.py - Quest Game POC, doel 1: een getekende game-map maken van de omgeving.

Gebruik:
    python3 make_map.py "Meenscharweg 39, 8467 SC Vegelinsoord"
    python3 make_map.py "Meenscharweg 39, 8467 SC Vegelinsoord" --radius 50 --out speelveld

Wat het doet:
    1. Zoekt de coordinaten van het adres op (PDOK Locatieserver, met Nominatim als reserve).
    2. Haalt de kaartdata rond het adres op uit OpenStreetMap (Overpass API).
    3. Tekent een game-map als SVG en HTML: speelveldgrens, waarschuwingszone,
       basis (het huis op het adres), wegen, sloten, bomen en andere objecten.
    4. Neemt eigen objecten mee uit erf.geojson (bomen, paden, grasveld...) als die in de
       uitvoermap staat, of via --extra. Handig voor een erf dat niet in OpenStreetMap staat.
    5. Schrijft playfield.json: middelpunt, straal en een lijst met objecten
       (afstand en richting vanaf de basis) die de AI later voor quests kan gebruiken.

Alleen de Python-standaardbibliotheek, geen installatie nodig.
Andere huizen dan de basis krijgen bewust geen label (privacy van de buren).
"""
import argparse
import datetime
import html
import json
import math
import os
import sys
import urllib.parse
import urllib.request

UA = "quest-game-poc/0.1 (speelveld-generator)"
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


# --------------------------------------------------------------------------- netwerk

def http_get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def http_post_json(url, data):
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def geocode(address):
    """Geeft (lat, lon, label) terug. PDOK is het nauwkeurigst voor Nederlandse adressen."""
    try:
        q = urllib.parse.urlencode({"q": address, "fq": "type:adres", "rows": 1})
        res = http_get_json("https://api.pdok.nl/bzk/locatieserver/search/v3_1/free?" + q)
        docs = res.get("response", {}).get("docs", [])
        if docs:
            point = docs[0]["centroide_ll"]  # "POINT(lon lat)"
            lon, lat = map(float, point[point.index("(") + 1:point.index(")")].split())
            return lat, lon, docs[0].get("weergavenaam", address)
    except Exception as e:  # noqa: BLE001
        print(f"  PDOK gaf geen resultaat ({e}), probeer Nominatim...", file=sys.stderr)
    q = urllib.parse.urlencode({"q": address, "format": "json", "limit": 1})
    res = http_get_json("https://nominatim.openstreetmap.org/search?" + q)
    if not res:
        raise SystemExit(f"Adres niet gevonden: {address}")
    return float(res[0]["lat"]), float(res[0]["lon"]), res[0].get("display_name", address)


def build_query(lat, lon, r):
    a = f"(around:{r},{lat},{lon})"
    keys = ["building", "highway", "landuse", "natural", "waterway", "leisure",
            "barrier", "amenity", "man_made", "bridge"]
    lines = [f"  way{a}[{k}];" for k in keys]
    lines.append(f'  relation{a}["type"="multipolygon"];')
    lines += [f"  node{a}[{k}];" for k in ["natural", "amenity", "leisure", "highway",
                                             "barrier", "tourism", "man_made"]]
    return (
        "[out:json][timeout:30];\n"
        f"is_in({lat},{lon})->.omgeving;\n"
        "(\n" + "\n".join(lines) + "\n"
        "  way(pivot.omgeving);\n"
        '  relation(pivot.omgeving)["type"="multipolygon"];\n'
        ");\nout geom;"
    )


def fetch_osm(lat, lon, r):
    query = build_query(lat, lon, r)
    last = None
    for url in OVERPASS_URLS:
        try:
            return http_post_json(url, {"data": query})
        except Exception as e:  # noqa: BLE001
            last = e
            print(f"  {url} faalde ({e}), probeer volgende...", file=sys.stderr)
    raise SystemExit(f"Kon geen kaartdata ophalen: {last}")


# --------------------------------------------------------------------------- geometrie

class Proj:
    """Lokale projectie: meters t.o.v. het middelpunt. x naar oost, y naar zuid (SVG)."""

    def __init__(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.kx = 111320.0 * math.cos(math.radians(lat0))
        self.ky = 110540.0

    def __call__(self, lat, lon):
        return ((lon - self.lon0) * self.kx, -(lat - self.lat0) * self.ky)

    def inverse(self, x, y):
        return (self.lat0 - y / self.ky, self.lon0 + x / self.kx)


def geom_to_xy(geometry, P):
    return [P(g["lat"], g["lon"]) for g in geometry if g]


def join_rings(parts):
    """Plakt losse way-stukken van een multipolygon aan elkaar tot gesloten ringen."""
    parts = [list(p) for p in parts if len(p) >= 2]
    rings = []
    eq = lambda a, b: abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6  # noqa: E731
    while parts:
        ring = parts.pop(0)
        changed = True
        while not eq(ring[0], ring[-1]) and changed:
            changed = False
            for i, p in enumerate(parts):
                if eq(ring[-1], p[0]):
                    ring += p[1:]
                elif eq(ring[-1], p[-1]):
                    ring += p[::-1][1:]
                elif eq(ring[0], p[-1]):
                    ring = p[:-1] + ring
                elif eq(ring[0], p[0]):
                    ring = p[::-1][:-1] + ring
                else:
                    continue
                parts.pop(i)
                changed = True
                break
        rings.append(ring)
    return rings


def point_in_ring(pt, ring):
    x, y = pt
    inside = False
    for i in range(len(ring)):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % len(ring)]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-12) + x1:
            inside = not inside
    return inside


def nearest_point(coords, target=(0.0, 0.0)):
    """Dichtstbijzijnde punt op een lijn/ring (ook tussen de knooppunten)."""
    best, bd = None, float("inf")
    tx, ty = target
    for (x1, y1), (x2, y2) in zip(coords, coords[1:] or coords):
        dx, dy = x2 - x1, y2 - y1
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((tx - x1) * dx + (ty - y1) * dy) / (dx * dx + dy * dy)))
        px, py = x1 + t * dx, y1 + t * dy
        d = math.hypot(px - tx, py - ty)
        if d < bd:
            best, bd = (px, py), d
    return best, bd


def centroid(ring):
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return (sum(xs) / len(xs), sum(ys) / len(ys))


def bearing_label(x, y):
    deg = (math.degrees(math.atan2(x, -y)) + 360) % 360
    return ["N", "NO", "O", "ZO", "Z", "ZW", "W", "NW"][int((deg + 22.5) // 45) % 8], round(deg)


# --------------------------------------------------------------------------- classificatie

AREA_STYLES = {
    # klasse: (vulkleur, randkleur, tekenvolgorde)
    "residential": ("#e9e4cf", "none", 0),
    "farmland":    ("#dfe6b3", "#c9d39a", 1),
    "meadow":      ("#cfe3a4", "#b6cf86", 1),
    "grass":       ("#bfdc8f", "#a5c874", 2),
    "garden":      ("#c6e09a", "#a9c97b", 2),
    "farmyard":    ("#e6d9b8", "#d1c299", 2),
    "paved":       ("#d9d6cf", "#c3bfb5", 3),
    "sand":        ("#efdfa8", "#dac985", 3),
    "scrub":       ("#a9cc7e", "#8fb663", 3),
    "wood":        ("#8cbd6b", "#6f9f52", 4),
    "playground":  ("#f3d38a", "#d8b45f", 5),
    "tree_belt":   ("#79ad5c", "#5a8f45", 4),
    "water":       ("#8fcbe8", "#5fa9cf", 6),
}


def classify_area(t):
    if t.get("natural") == "water" or t.get("waterway") == "riverbank" or \
            t.get("landuse") in ("basin", "reservoir") or t.get("water"):
        return "water"
    lu, nat, lei = t.get("landuse"), t.get("natural"), t.get("leisure")
    if lei == "playground":
        return "playground"
    if lu in ("forest",) or nat == "wood":
        return "wood"
    if nat in ("scrub", "heath"):
        return "scrub"
    if nat in ("sand", "beach"):
        return "sand"
    if lu in ("grass", "village_green", "recreation_ground") or nat == "grassland" or lei in ("park", "pitch"):
        return "grass"
    if lei == "garden" or lu == "allotments":
        return "garden"
    if lu == "meadow":
        return "meadow"
    if lu in ("farmland", "orchard", "plant_nursery"):
        return "farmland"
    if lu == "farmyard":
        return "farmyard"
    if t.get("amenity") == "parking" or t.get("area:highway") or lu in ("construction",):
        return "paved"
    if lu in ("residential", "commercial", "industrial", "retail"):
        return "residential"
    return None


ROAD_WIDTH = {
    "motorway": 12, "trunk": 10, "primary": 8, "secondary": 7, "tertiary": 6.5,
    "residential": 5.5, "unclassified": 5.5, "living_street": 5, "road": 5,
    "service": 3.5, "track": 3, "pedestrian": 4,
}
PATH_TYPES = {"footway", "path", "cycleway", "bridleway", "steps", "corridor"}
WATERWAY_WIDTH = {"ditch": 1.6, "drain": 1.8, "stream": 2.5, "canal": 8, "river": 12}

# Objecten die als quest-doel kunnen dienen: tag -> (type, Nederlandse naam, prioriteit)
POI_TAGS = [
    (("leisure", "playground"), "speeltuin", "Speeltuin", 1),
    (("amenity", "bench"), "bankje", "Bankje", 1),
    (("leisure", "picnic_table"), "picknicktafel", "Picknicktafel", 1),
    (("amenity", "post_box"), "brievenbus", "Brievenbus", 2),
    (("tourism", "information"), "infobord", "Informatiebord", 2),
    (("man_made", "bridge"), "brug", "Brug", 1),
    (("bridge", "yes"), "brug", "Brug", 1),
    (("barrier", "gate"), "hek", "Hek", 2),
    (("barrier", "stile"), "overstapje", "Overstapje", 2),
    (("amenity", "waste_basket"), "afvalbak", "Afvalbak", 3),
    (("highway", "street_lamp"), "lantaarnpaal", "Lantaarnpaal", 3),
    (("man_made", "flagpole"), "vlaggenmast", "Vlaggenmast", 2),
    (("natural", "tree"), "boom", "Boom", 2),
]


def classify_poi(t):
    for (k, v), typ, label, prio in POI_TAGS:
        if t.get(k) == v:
            return typ, label, prio
    return None


# --------------------------------------------------------------------------- data verwerken

EXTRA_AREA = {"tree_belt": "tree_belt", "wood": "wood", "lawn": "grass", "grass": "grass",
              "paved": "paved", "garden": "garden", "water": "water", "playground": "playground", "sand": "sand"}


def load_extra(path, P):
    """Leest een GeoJSON-bestand met eigen objecten (properties.kind bepaalt het soort object)."""
    with open(path, encoding="utf-8") as f:
        fc = json.load(f)
    out = {"areas": [], "paths": [], "barriers": [], "buildings": [], "waterlines": [], "trees": [], "pois": []}
    for i, ft in enumerate(fc.get("features", [])):
        g, pr = ft.get("geometry") or {}, ft.get("properties") or {}
        kind, t = pr.get("kind"), g.get("type")
        xy = lambda c: P(c[1], c[0])  # noqa: E731  GeoJSON = [lon, lat]
        if t == "Polygon":
            rings = [[xy(c) for c in r] for r in g["coordinates"]]
            if kind == "shed" or kind == "building":
                out["buildings"].append({"ring": rings[0], "tags": {"building": "yes"}, "extra": True})
            elif kind in EXTRA_AREA:
                out["areas"].append({"rings": rings, "cls": EXTRA_AREA[kind], "tags": {}})
        elif t == "LineString":
            coords = [xy(c) for c in g["coordinates"]]
            if kind == "path":
                out["paths"].append({"coords": coords, "tags": {"highway": "path"}})
            elif kind in ("hedge", "fence", "wall"):
                out["barriers"].append({"coords": coords, "kind": kind})
            elif kind in ("ditch", "stream"):
                out["waterlines"].append({"coords": coords, "tags": {"waterway": kind}, "w": WATERWAY_WIDTH[kind]})
        elif t == "Point":
            x, y = xy(g["coordinates"])
            if kind == "tree":
                out["trees"].append((x, y, float(pr.get("r", 2.3))))
            elif kind == "poi" and pr.get("label"):
                typ = pr.get("poi_type", "plek")
                out["pois"].append({"type": typ, "label": pr["label"], "prio": 0, "x": x, "y": y,
                                    "dist": math.hypot(x, y), "osm": f"extra/{i}", "extra": True})
    return out, fc.get("source", os.path.basename(path))


def extract(osm, P, radius, extra=None):
    areas, roads, paths, waterlines, barriers, buildings, trees, pois = [], [], [], [], [], [], [], []
    seen = set()

    def add_poi(typ, label, prio, x, y, tags, oid):
        d = math.hypot(x, y)
        if d <= radius:
            name = tags.get("name")
            pois.append({"type": typ, "label": f"{label} '{name}'" if name else label,
                         "prio": prio, "x": x, "y": y, "dist": d, "osm": oid})

    for el in osm.get("elements", []):
        key = (el["type"], el["id"])
        if key in seen:
            continue
        seen.add(key)
        t = el.get("tags", {})
        oid = f"{el['type']}/{el['id']}"

        if el["type"] == "node":
            x, y = P(el["lat"], el["lon"])
            if t.get("natural") == "tree":
                trees.append((x, y, 2.3))
            p = classify_poi(t)
            if p:
                add_poi(*p, x, y, t, oid)
            continue

        if el["type"] == "way":
            coords = geom_to_xy(el.get("geometry", []), P)
            if len(coords) < 2:
                continue
            closed = len(coords) > 3 and math.hypot(coords[0][0] - coords[-1][0], coords[0][1] - coords[-1][1]) < 0.01
            if "building" in t:
                if closed:
                    buildings.append({"ring": coords, "tags": t})
                continue
            if "highway" in t and t.get("area") != "yes":
                hw = t["highway"]
                if hw in PATH_TYPES:
                    paths.append({"coords": coords, "tags": t})
                elif hw in ROAD_WIDTH or hw.endswith("_link"):
                    roads.append({"coords": coords, "tags": t, "w": ROAD_WIDTH.get(hw.replace("_link", ""), 5)})
                if t.get("bridge") == "yes":
                    (bx, by), d = nearest_point(coords)
                    if d <= radius:
                        add_poi("brug", "Brug", 1, bx, by, t, oid)
                continue
            if "waterway" in t and t["waterway"] in WATERWAY_WIDTH:
                waterlines.append({"coords": coords, "tags": t, "w": WATERWAY_WIDTH[t["waterway"]]})
                (wx, wy), d = nearest_point(coords)
                if d <= radius:
                    label = {"ditch": "Sloot", "drain": "Sloot", "stream": "Beek", "canal": "Vaart", "river": "Rivier"}[t["waterway"]]
                    add_poi("water", label, 1, wx, wy, t, oid)
                continue
            if "barrier" in t and t["barrier"] in ("hedge", "fence", "wall", "retaining_wall"):
                barriers.append({"coords": coords, "kind": t["barrier"]})
                continue
            cls = classify_area(t) if closed else None
            if cls:
                areas.append({"rings": [coords], "cls": cls, "tags": t})
                if cls in ("water", "playground"):
                    (ax, ay), d = nearest_point(coords)
                    if point_in_ring((0, 0), coords):
                        ax, ay, d = 0, 0, 0
                    if d <= radius:
                        add_poi(cls if cls == "water" else "speeltuin",
                                "Water" if cls == "water" else "Speeltuin", 1, ax, ay, t, oid)
            p = classify_poi(t)
            if p and closed and not cls:
                cx, cy = centroid(coords)
                add_poi(*p, cx, cy, t, oid)
            continue

        if el["type"] == "relation":
            cls = classify_area(t)
            is_building = "building" in t
            if not cls and not is_building:
                continue
            outers = [geom_to_xy(m.get("geometry", []), P) for m in el.get("members", [])
                      if m.get("type") == "way" and m.get("role") in ("outer", "")]
            inners = [geom_to_xy(m.get("geometry", []), P) for m in el.get("members", [])
                      if m.get("type") == "way" and m.get("role") == "inner"]
            rings = join_rings(outers) + join_rings(inners)
            rings = [r for r in rings if len(r) >= 3]
            if not rings:
                continue
            if is_building:
                for r in join_rings(outers):
                    if len(r) >= 3:
                        buildings.append({"ring": r, "tags": t})
            else:
                areas.append({"rings": rings, "cls": cls, "tags": t})

    if extra:
        areas += extra["areas"]
        paths += extra["paths"]
        barriers += extra["barriers"]
        buildings += extra["buildings"]
        waterlines += extra["waterlines"]
        trees += extra["trees"]
        pois.extend(p for p in extra["pois"] if p["dist"] <= radius)
        # eigen bijgebouwen: gebouwen waarin een eigen 'schuur'-doel ligt
        for b in buildings:
            if any(p["type"] == "schuur" and point_in_ring((p["x"], p["y"]), b["ring"]) for p in extra["pois"]):
                b["own"] = True

    # Basis = gebouw waar het adrespunt in ligt (of het dichtstbijzijnde binnen 15 m)
    base = None
    for b in buildings:
        if point_in_ring((0, 0), b["ring"]):
            base = b
            break
    if base is None and buildings:
        cand = min(buildings, key=lambda b: nearest_point(b["ring"])[1])
        if nearest_point(cand["ring"])[1] < 15:
            base = cand

    # Ontdubbelen: water/brug maximaal 1 punt per object, max. 3 waterpunten
    out, water_count = [], 0
    for p in sorted(pois, key=lambda p: (p["prio"], p["dist"])):
        if any(q["osm"] == p["osm"] for q in out):
            continue
        if any(q["type"] == p["type"] and math.hypot(q["x"] - p["x"], q["y"] - p["y"]) < 3 for q in out):
            continue
        if p["type"] == "water":
            water_count += 1
            if water_count > 3:
                continue
        out.append(p)
    out = out[:20]
    out.sort(key=lambda p: p["dist"])
    for i, p in enumerate(out, 1):
        p["id"] = i

    areas.sort(key=lambda a: AREA_STYLES[a["cls"]][2])
    return dict(areas=areas, roads=roads, paths=paths, waterlines=waterlines, barriers=barriers,
                buildings=buildings, base=base, trees=trees, pois=out)


# --------------------------------------------------------------------------- tekenen

def fmt(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def path_d(coords, close=False):
    if not coords:
        return ""
    d = "M" + " L".join(f"{fmt(x)},{fmt(y)}" for x, y in coords)
    return d + (" Z" if close else "")


POI_ICON = {
    "boom": "🌳", "bankje": "🪑", "speeltuin": "🛝", "water": "💧", "brug": "🌉", "hek": "🚪",
    "brievenbus": "📮", "afvalbak": "🗑", "lantaarnpaal": "💡", "picknicktafel": "🧺",
    "infobord": "ℹ", "vlaggenmast": "🚩", "overstapje": "🪜",
    "gras": "🌿", "schuur": "🏚", "erf": "🧱", "poort": "🚧", "pad": "👣", "plek": "📍",
}


def render_svg(d, radius, warn, label):
    h = radius * 1.32
    vb = f"{fmt(-h)} {fmt(-h)} {fmt(2 * h)} {fmt(2 * h)}"
    s = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" '
             f'aria-label="Game-map rond {html.escape(label)}" style="font-family:\'Trebuchet MS\',Verdana,sans-serif">')
    s.append(f'''<defs>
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
</defs>''')
    # ondergrond
    s.append(f'<rect x="{fmt(-h)}" y="{fmt(-h)}" width="{fmt(2 * h)}" height="{fmt(2 * h)}" fill="#dfe8bf"/>')
    s.append('<g filter="url(#schets)">')
    for a in d["areas"]:
        fill, stroke, _ = AREA_STYLES[a["cls"]]
        dd = " ".join(path_d(r, True) for r in a["rings"])
        s.append(f'<path d="{dd}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="0.5"/>')
        if a["cls"] in ("wood", "tree_belt"):
            s.append(f'<path d="{dd}" fill="url(#kruinen)" fill-rule="evenodd"/>')
    for w in d["waterlines"]:
        s.append(f'<path d="{path_d(w["coords"])}" fill="none" stroke="#5fa9cf" stroke-width="{w["w"] + 0.8}" stroke-linecap="round" stroke-linejoin="round"/>')
        s.append(f'<path d="{path_d(w["coords"])}" fill="none" stroke="#8fcbe8" stroke-width="{w["w"]}" stroke-linecap="round" stroke-linejoin="round"/>')
    for b in d["barriers"]:
        if b["kind"] == "hedge":
            s.append(f'<path d="{path_d(b["coords"])}" fill="none" stroke="#5e9a45" stroke-width="1.6" stroke-linecap="round"/>')
        elif b["kind"] == "fence":
            s.append(f'<path d="{path_d(b["coords"])}" fill="none" stroke="#8a6a48" stroke-width="0.35" stroke-dasharray="1.2 0.6"/>')
        else:
            s.append(f'<path d="{path_d(b["coords"])}" fill="none" stroke="#9a8f86" stroke-width="0.6"/>')
    for r in d["roads"]:
        s.append(f'<path d="{path_d(r["coords"])}" fill="none" stroke="#a8998a" stroke-width="{r["w"] + 1}" stroke-linecap="round" stroke-linejoin="round"/>')
    for r in d["roads"]:
        s.append(f'<path d="{path_d(r["coords"])}" fill="none" stroke="#f6f1e4" stroke-width="{r["w"]}" stroke-linecap="round" stroke-linejoin="round"/>')
    for p in d["paths"]:
        s.append(f'<path d="{path_d(p["coords"])}" fill="none" stroke="#b07d4f" stroke-width="0.7" stroke-dasharray="1.6 1" stroke-linecap="round"/>')
    for b in d["buildings"]:
        is_base = b is d["base"]
        sh = [(x + 0.8, y + 0.8) for x, y in b["ring"]]
        s.append(f'<path d="{path_d(sh, True)}" fill="#3b2f2a" fill-opacity="0.25"/>')
        own = b.get("own") or b.get("extra")
        fill = "#e8733a" if is_base else ("#f0a679" if own else "#c9b8a6")
        stroke = "#9c4318" if is_base else ("#b8612f" if own else "#8f7c6a")
        s.append(f'<path d="{path_d(b["ring"], True)}" fill="{fill}" stroke="{stroke}" stroke-width="0.4"/>')
    s.append('</g>')
    # bomen (zonder vervorming, blijven rond)
    for x, y, r in d["trees"]:
        s.append(f'<circle cx="{fmt(x + 0.6)}" cy="{fmt(y + 0.7)}" r="{fmt(r)}" fill="#3b2f2a" fill-opacity="0.2"/>'
                 f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}" fill="url(#boomkruin)" stroke="#2f5e27" stroke-width="0.3"/>')
    # straatnamen
    done = set()
    for r in sorted(d["roads"], key=lambda r: -len(r["coords"])):
        name = r["tags"].get("name")
        if not name or name in done:
            continue
        best = None
        for (x1, y1), (x2, y2) in zip(r["coords"], r["coords"][1:]):
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            if abs(mx) > h * 0.9 or abs(my) > h * 0.9:
                continue
            ln = math.hypot(x2 - x1, y2 - y1)
            if best is None or ln > best[0]:
                best = (ln, mx, my, math.degrees(math.atan2(y2 - y1, x2 - x1)))
        if best and best[0] > 12:
            ang = best[3]
            if ang > 90:
                ang -= 180
            if ang < -90:
                ang += 180
            done.add(name)
            s.append(f'<text x="{fmt(best[1])}" y="{fmt(best[2])}" transform="rotate({fmt(ang)} {fmt(best[1])} {fmt(best[2])})" '
                     f'font-size="2.6" fill="#6b5a4a" text-anchor="middle" dominant-baseline="central" '
                     f'letter-spacing="0.3">{html.escape(name)}</text>')
    # buiten het speelveld: verduisterd en gearceerd
    ring = f"M{fmt(-h)},{fmt(-h)} H{fmt(h)} V{fmt(h)} H{fmt(-h)} Z M{fmt(radius)},0 A{fmt(radius)},{fmt(radius)} 0 1,0 {fmt(-radius)},0 A{fmt(radius)},{fmt(radius)} 0 1,0 {fmt(radius)},0 Z"
    s.append(f'<path d="{ring}" fill="#2a2320" fill-opacity="0.45" fill-rule="evenodd"/>')
    s.append(f'<path d="{ring}" fill="url(#arcering)" fill-rule="evenodd"/>')
    # grenzen
    s.append(f'<circle r="{fmt(warn)}" fill="none" stroke="#f0a020" stroke-width="0.6" stroke-dasharray="2 1.4"/>')
    s.append(f'<circle r="{fmt(radius)}" fill="none" stroke="#d6332a" stroke-width="1.1" stroke-dasharray="3 1.5"/>')
    s.append(f'<text x="0" y="{fmt(-radius - 1.8)}" font-size="2.6" font-weight="700" fill="#ffd9cc" text-anchor="middle">GRENS · {radius:g} m</text>')
    # basis
    bx, by = (centroid(d["base"]["ring"]) if d["base"] else (0, 0))
    s.append(f'<g transform="translate({fmt(bx)} {fmt(by)})">'
             f'<circle r="3.4" fill="#fff6e8" stroke="#9c4318" stroke-width="0.6"/>'
             f'<path d="M0,-2.2 L0.65,-0.7 2.2,-0.6 1,0.4 1.4,2 0,1.1 -1.4,2 -1,0.4 -2.2,-0.6 -0.65,-0.7 Z" fill="#e8733a"/>'
             f'<text y="6.2" font-size="2.6" font-weight="700" fill="#5a2a10" text-anchor="middle" '
             f'stroke="#fff6e8" stroke-width="0.6" paint-order="stroke">BASIS</text></g>')
    # objecten
    for p in d["pois"]:
        s.append(f'<g transform="translate({fmt(p["x"])} {fmt(p["y"])})">'
                 f'<circle r="2" fill="#2d4a7a" stroke="#fff" stroke-width="0.45"/>'
                 f'<text font-size="2.2" font-weight="700" fill="#fff" text-anchor="middle" dominant-baseline="central">{p["id"]}</text></g>')
    # kompas en schaal
    cx, cy = h - 8, -h + 9
    s.append(f'<g transform="translate({fmt(cx)} {fmt(cy)})"><circle r="5.5" fill="#fff6e8" fill-opacity="0.9" stroke="#3b2f2a" stroke-width="0.3"/>'
             f'<path d="M0,-4.4 L1.4,0 0,-0.8 -1.4,0 Z" fill="#d6332a"/><path d="M0,4.4 L1.4,0 0,0.8 -1.4,0 Z" fill="#3b2f2a"/>'
             f'<text y="-6.4" font-size="2.4" font-weight="700" fill="#fff6e8" text-anchor="middle">N</text></g>')
    sx, sy = -h + 4, h - 5
    s.append(f'<g transform="translate({fmt(sx)} {fmt(sy)})"><rect x="-1.5" y="-4.2" width="23" height="6" rx="1" fill="#fff6e8" fill-opacity="0.9"/>'
             f'<rect width="10" height="1" fill="#3b2f2a"/><rect x="10" width="10" height="1" fill="#fff" stroke="#3b2f2a" stroke-width="0.2"/>'
             f'<text y="-1.2" font-size="2.2" fill="#3b2f2a">0</text><text x="10" y="-1.2" font-size="2.2" fill="#3b2f2a" text-anchor="middle">10</text>'
             f'<text x="20" y="-1.2" font-size="2.2" fill="#3b2f2a" text-anchor="middle">20 m</text></g>')
    s.append(f'<rect x="{fmt(-h)}" y="{fmt(-h)}" width="{fmt(2 * h)}" height="{fmt(2 * h)}" filter="url(#papier)" pointer-events="none"/>')
    s.append('</svg>')
    return "\n".join(s)


def render_html(svg, d, meta):
    rows = []
    for p in d["pois"]:
        rows.append(f'<li><span class="n">{p["id"]}</span><span class="ic">{POI_ICON.get(p["type"], "•")}</span>'
                    f'<span class="nm">{html.escape(p["label"])}</span>'
                    f'<span class="ds">{p["dist"]:.0f} m {p["dir"]}</span></li>')
    poi_list = "\n".join(rows) or '<li class="leeg">Geen bijzondere objecten gevonden binnen het speelveld.</li>'
    counts = (f'{len(d["buildings"])} gebouwen · {len(d["roads"]) + len(d["paths"])} wegen/paden · '
              f'{len(d["waterlines"])} sloten/waterlopen · {len(d["trees"])} bomen')
    return f'''<!doctype html>
<html lang="nl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Speelveld {html.escape(meta["short"])}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Bungee&family=Nunito:wght@400;700&display=swap" rel="stylesheet">
<style>
/* Kaart links, legenda als "questlog" rechts; stapelt op smalle schermen */
:root {{ --bg:#1f2a24; --panel:#fff6e8; --ink:#3b2f2a; --muted:#7a6a5c; --accent:#e8733a; --blue:#2d4a7a;
        --display:'Bungee','Trebuchet MS',sans-serif; --body:'Nunito','Trebuchet MS',Verdana,sans-serif; }}
* {{ box-sizing:border-box }}
body {{ margin:0; background:var(--bg); color:var(--ink); font-family:var(--body); }}
.wrap {{ max-width:1180px; margin:0 auto; padding:24px 16px; display:grid; grid-template-columns:minmax(0,1fr) 340px; gap:20px; }}
@media (max-width:860px) {{ .wrap {{ grid-template-columns:1fr }} }}
.map {{ background:var(--panel); border-radius:14px; padding:10px; box-shadow:0 10px 30px rgba(0,0,0,.35) }}
.map svg {{ width:100%; height:auto; display:block; border-radius:8px }}
aside {{ background:var(--panel); border-radius:14px; padding:18px 18px 12px; align-self:start }}
h1 {{ font-family:var(--display); font-weight:400; font-size:22px; margin:0 0 4px; letter-spacing:.5px; color:var(--ink) }}
.sub {{ color:var(--muted); font-size:13px; margin:0 0 14px }}
h2 {{ font-size:12px; text-transform:uppercase; letter-spacing:1.5px; color:var(--muted); margin:16px 0 8px }}
ul {{ list-style:none; margin:0; padding:0; display:grid; gap:6px }}
li {{ display:grid; grid-template-columns:24px 22px minmax(0,1fr) auto; gap:8px; align-items:center; font-size:14px }}
.n {{ width:22px; height:22px; border-radius:50%; background:var(--blue); color:#fff; font-weight:700; font-size:12px; display:grid; place-items:center }}
.ds {{ color:var(--muted); font-variant-numeric:tabular-nums; font-size:13px }}
.leeg {{ display:block; color:var(--muted) }}
.key {{ display:grid; gap:6px; font-size:13px }}
.key div {{ display:flex; gap:8px; align-items:center }}
.sw {{ width:22px; height:10px; border-radius:3px; flex:none }}
.foot {{ color:var(--muted); font-size:11px; margin-top:16px; line-height:1.5 }}
</style></head><body>
<div class="wrap">
  <div class="map">{svg}</div>
  <aside>
    <h1>Speelveld</h1>
    <p class="sub">{html.escape(meta["label"])}<br>Straal {meta["radius"]:g} m · waarschuwing vanaf {meta["warn"]:g} m</p>
    <h2>Questdoelen in het speelveld</h2>
    <ul>{poi_list}</ul>
    <h2>Legenda</h2>
    <div class="key">
      <div><span class="sw" style="background:#e8733a"></span>Basis (jouw adres)</div>
      <div><span class="sw" style="background:transparent;border:2px dashed #f0a020"></span>Waarschuwingszone: lampje oranje</div>
      <div><span class="sw" style="background:transparent;border:2px dashed #d6332a"></span>Grens: lampje rood</div>
      <div><span class="sw" style="background:#8fcbe8"></span>Water en sloten</div>
      <div><span class="sw" style="background:#f6f1e4;border:1px solid #a8998a"></span>Weg</div>
      <div><span class="sw" style="background:transparent;border-top:2px dashed #b07d4f;height:0"></span>Pad</div>
      <div><span class="sw" style="background:#79ad5c"></span>Bomen en bomensingel</div>
    </div>
    <p class="foot">{counts}<br>Kaartdata © OpenStreetMap-bijdragers (ODbL){meta["extra_note"]} · gemaakt {meta["date"]}</p>
  </aside>
</div>
</body></html>'''


def circle_polygon(P, radius, n=64):
    pts = []
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        lat, lon = P.inverse(radius * math.sin(a), -radius * math.cos(a))
        pts.append([round(lon, 7), round(lat, 7)])
    return pts


# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Maak een getekende game-map rond een adres.")
    ap.add_argument("address", help='bijv. "Meenscharweg 39, 8467 SC Vegelinsoord"')
    ap.add_argument("--radius", type=float, default=50, help="straal van het speelveld in meters (standaard 50)")
    ap.add_argument("--warn", type=float, default=None, help="begin waarschuwingszone in meters (standaard straal - 10)")
    ap.add_argument("--out", default="speelveld", help="uitvoermap (standaard ./speelveld)")
    ap.add_argument("--lat", type=float, help="sla geocoding over: breedtegraad")
    ap.add_argument("--lon", type=float, help="sla geocoding over: lengtegraad")
    ap.add_argument("--extra", help="GeoJSON met eigen objecten (standaard <out>/erf.geojson als die bestaat)")
    ap.add_argument("--osm-file", help="gebruik eerder opgeslagen osm_raw.json in plaats van downloaden")
    args = ap.parse_args()

    radius = args.radius
    warn = args.warn if args.warn is not None else max(radius - 10, radius * 0.75)
    os.makedirs(args.out, exist_ok=True)

    print("1/4  Adres opzoeken...")
    if args.lat is not None and args.lon is not None:
        lat, lon, label = args.lat, args.lon, args.address
    else:
        lat, lon, label = geocode(args.address)
    print(f"     {label}  ({lat:.6f}, {lon:.6f})")

    print("2/4  Kaartdata ophalen uit OpenStreetMap...")
    if args.osm_file:
        with open(args.osm_file, encoding="utf-8") as f:
            osm = json.load(f)
    else:
        osm = fetch_osm(lat, lon, int(radius * 1.4 + 10))
        with open(os.path.join(args.out, "osm_raw.json"), "w", encoding="utf-8") as f:
            json.dump(osm, f)
    print(f"     {len(osm.get('elements', []))} kaartelementen ontvangen")

    print("3/4  Speelveld analyseren...")
    P = Proj(lat, lon)
    extra_path = args.extra or os.path.join(args.out, "erf.geojson")
    extra, extra_src = (None, None)
    if os.path.exists(extra_path):
        extra, extra_src = load_extra(extra_path, P)
        print(f"     eigen objecten uit {extra_path}: {len(extra['trees'])} bomen, {len(extra['areas'])} vlakken, "
              f"{len(extra['paths'])} paden, {len(extra['pois'])} questdoelen")
    elif args.extra:
        raise SystemExit(f"Bestand niet gevonden: {args.extra}")
    d = extract(osm, P, radius, extra)
    for p in d["pois"]:
        p["dir"], p["bearing"] = bearing_label(p["x"], p["y"])
    base_note = "gevonden" if d["base"] else "niet gevonden (adrespunt gebruikt)"
    print(f"     basisgebouw {base_note}, {len(d['pois'])} questdoelen")

    print("4/4  Kaart tekenen...")
    meta = {"label": label, "short": label.split(",")[0], "radius": radius, "warn": warn,
            "date": datetime.date.today().isoformat(),
            "extra_note": " · erf overgetrokken van luchtfoto" if extra else ""}
    svg = render_svg(d, radius, warn, label)
    with open(os.path.join(args.out, "map.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    with open(os.path.join(args.out, "map.html"), "w", encoding="utf-8") as f:
        f.write(render_html(svg, d, meta))

    playfield = {
        "address": label,
        "center": {"lat": lat, "lon": lon},
        "radius_m": radius,
        "warning_radius_m": warn,
        "boundary": {"type": "Polygon", "coordinates": [circle_polygon(P, radius)]},
        "base_building_found": d["base"] is not None,
        "counts": {"buildings": len(d["buildings"]), "roads": len(d["roads"]), "paths": len(d["paths"]),
                   "waterways": len(d["waterlines"]), "trees": len(d["trees"])},
        "pois": [{
            "id": p["id"], "type": p["type"], "label": p["label"],
            "lat": round(P.inverse(p["x"], p["y"])[0], 7), "lon": round(P.inverse(p["x"], p["y"])[1], 7),
            "distance_m": round(p["dist"], 1), "direction": p["dir"], "bearing_deg": p["bearing"],
            "source": "erf" if p.get("extra") else "osm",
            "osm_id": None if p.get("extra") else p["osm"],
        } for p in d["pois"]],
        "extra_source": extra_src,
        "generated": meta["date"],
        "attribution": "© OpenStreetMap contributors (ODbL)",
    }
    with open(os.path.join(args.out, "playfield.json"), "w", encoding="utf-8") as f:
        json.dump(playfield, f, ensure_ascii=False, indent=2)

    print(f"\nKlaar! Open {os.path.join(args.out, 'map.html')} in je browser.")
    print(f"Voor de AI: {os.path.join(args.out, 'playfield.json')}")


if __name__ == "__main__":
    main()
