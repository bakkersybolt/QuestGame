"""Places inside the play area from OpenStreetMap, via the Overpass API.

A fixed set of kinds (sprint 1 decisions): playgrounds, benches, squares, parks, pitches, picnic tables,
fountains and named trees. Ways and relations come with their center (`out center;`).
"""

import logging
from dataclasses import dataclass
from typing import Any

import httpx

from app.core.config import settings
from app.schemas.play_area import PlaceKind
from app.services.geocoding import ExternalServiceError
from app.services.geometry import to_shape

logger = logging.getLogger(__name__)

# A busy Overpass server first queues the query (measured: 24-33 s for a tiny area), and only then runs it
# (at most `[timeout:25]`). The frontend waits longer than this (`FETCH_OSM_TIMEOUT_MS`).
TIMEOUT_S = 60.0
MAX_NAME_LENGTH = 100

# Name of an OSM place without a name: the Dutch label of its kind (the same texts as the frontend)
DEFAULT_NAMES: dict[PlaceKind, str] = {
    PlaceKind.PLAYGROUND: "Speeltuin",
    PlaceKind.BENCH: "Bankje",
    PlaceKind.SQUARE: "Plein",
    PlaceKind.PARK: "Park",
    PlaceKind.PITCH: "Sportveld",
    PlaceKind.PICNIC_TABLE: "Picknicktafel",
    PlaceKind.FOUNTAIN: "Fontein",
    PlaceKind.TREE: "Boom",
}

# (key, value) -> kind, in order of priority when an object has more than one of these tags
TAG_KINDS: list[tuple[str, str, PlaceKind]] = [
    ("leisure", "playground", PlaceKind.PLAYGROUND),
    ("leisure", "pitch", PlaceKind.PITCH),
    ("leisure", "park", PlaceKind.PARK),
    ("leisure", "picnic_table", PlaceKind.PICNIC_TABLE),
    ("tourism", "picnic_site", PlaceKind.PICNIC_TABLE),
    ("amenity", "fountain", PlaceKind.FOUNTAIN),
    ("amenity", "bench", PlaceKind.BENCH),
    ("place", "square", PlaceKind.SQUARE),
    ("natural", "tree", PlaceKind.TREE),
]


@dataclass(frozen=True)
class OsmPlace:
    osm_id: str
    name: str
    kind: PlaceKind
    lat: float
    lon: float


def build_query(boundary: dict[str, Any]) -> str:
    """Overpass QL for all wanted kinds inside the boundary (`poly:` takes "lat lon lat lon ...")."""
    coords = list(to_shape(boundary).exterior.coords)[:-1]
    poly = " ".join(f"{lat} {lon}" for lon, lat in coords)
    area = f'(poly:"{poly}")'
    return (
        "[out:json][timeout:25];\n"
        "(\n"
        f'  nwr["leisure"~"^(playground|park|pitch|picnic_table)$"]{area};\n'
        f'  nwr["amenity"~"^(bench|fountain)$"]{area};\n'
        f'  nwr["tourism"="picnic_site"]{area};\n'
        f'  nwr["place"="square"]{area};\n'
        f'  nwr["natural"="tree"]["name"]{area};\n'
        ");\n"
        "out center;"
    )


def kind_for(tags: dict[str, str]) -> PlaceKind | None:
    """The kind for these OSM tags, or None if the object is not wanted (e.g. a tree without a name)."""
    for key, value, kind in TAG_KINDS:
        if tags.get(key) == value:
            if kind is PlaceKind.TREE and not tags.get("name"):
                return None
            return kind
    return None


def parse_elements(data: dict[str, Any]) -> list[OsmPlace]:
    """The wanted places in an Overpass answer; elements without a position or a known kind are skipped."""
    elements = data.get("elements")
    if not isinstance(elements, list):
        raise ExternalServiceError("Overpass: answer without elements")
    places: list[OsmPlace] = []
    for element in elements:
        tags = element.get("tags") or {}
        kind = kind_for(tags)
        position = element.get("center") or element
        lat, lon = position.get("lat"), position.get("lon")
        if kind is None or lat is None or lon is None:
            continue
        name = (tags.get("name") or "").strip() or DEFAULT_NAMES[kind]
        places.append(
            OsmPlace(
                osm_id=f"{element['type']}/{element['id']}",
                name=name[:MAX_NAME_LENGTH],
                kind=kind,
                lat=float(lat),
                lon=float(lon),
            )
        )
    return places


async def fetch_places(boundary: dict[str, Any], http: httpx.AsyncClient) -> list[OsmPlace]:
    """The OSM places inside the boundary. Raises ExternalServiceError when Overpass fails."""
    try:
        response = await http.post(
            settings.OVERPASS_URL,
            data={"data": build_query(boundary)},
            headers={"User-Agent": settings.OSM_USER_AGENT},
            timeout=TIMEOUT_S,
        )
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Overpass request failed: %r", exc)
        raise ExternalServiceError("Overpass failed") from exc
    if not isinstance(data, dict):
        raise ExternalServiceError("Overpass: unexpected answer")
    try:
        return parse_elements(data)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ExternalServiceError(f"Overpass: unusable element ({exc})") from exc
