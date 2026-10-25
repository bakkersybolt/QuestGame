"""Address search: PDOK Locatieserver first (Dutch addresses), Nominatim (OpenStreetMap) as the reserve.

Stores nothing; the result only moves the map and sets the base. Both give short, unique names:
PDOK's `weergavenaam` ("Meenscharweg 39, 8467SC Vegelinsoord"), and for Nominatim a name built from the
address parts (`addressdetails=1`). Results with the same name are merged (the first one wins).

Nominatim's usage policy: an identifying User-Agent and at most 1 request per second. The shared HTTP helpers
live in `app/services/http.py`.
"""

import logging
import re
from typing import Any

import httpx

from app.core.config import settings
from app.schemas.play_area import GeocodeResult
from app.services.http import ExternalServiceError, RateLimiter

logger = logging.getLogger(__name__)

MAX_RESULTS = 5
TIMEOUT_S = 10.0
# Nominatim names without usable address parts: the first parts of `display_name`
NOMINATIM_NAME_PARTS = 3

nominatim_limiter = RateLimiter(1.0)

_POINT = re.compile(r"^\s*POINT\s*\(\s*(-?[\d.]+)\s+(-?[\d.]+)\s*\)\s*$")


def _unique(results: list[GeocodeResult]) -> list[GeocodeResult]:
    """At most MAX_RESULTS, without two results with the same name (case-insensitive)."""
    seen: set[str] = set()
    unique: list[GeocodeResult] = []
    for result in results:
        key = result.display_name.casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(result)
        if len(unique) == MAX_RESULTS:
            break
    return unique


# --- PDOK Locatieserver -----------------------------------------------------------------------------


def _parse_point(value: str) -> tuple[float, float]:
    """`"POINT(lon lat)"` -> `(lat, lon)`."""
    match = _POINT.match(value)
    if match is None:
        raise ValueError(f"no POINT: {value!r}")
    return float(match.group(2)), float(match.group(1))


def _parse_pdok(data: Any) -> list[GeocodeResult]:
    try:
        docs = data["response"]["docs"]
        results = []
        for doc in docs:
            lat, lon = _parse_point(doc["centroide_ll"])
            results.append(GeocodeResult(display_name=doc["weergavenaam"], lat=lat, lon=lon))
    except (KeyError, TypeError, ValueError) as exc:
        raise ExternalServiceError(f"PDOK: unusable result ({exc!r})") from exc
    return _unique(results)


async def search_pdok(q: str, http: httpx.AsyncClient) -> list[GeocodeResult]:
    """Addresses from the PDOK Locatieserver (`fq=type:adres`). ExternalServiceError when PDOK fails."""
    try:
        response = await http.get(
            settings.PDOK_LOCATIESERVER_URL,
            params={"q": q, "fq": "type:adres", "rows": MAX_RESULTS, "fl": "weergavenaam,centroide_ll"},
            timeout=TIMEOUT_S,
        )
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("PDOK search failed: %r", exc)
        raise ExternalServiceError("PDOK failed") from exc
    return _parse_pdok(data)


# --- Nominatim ---------------------------------------------------------------------------------------


def _short_name(item: dict[str, Any]) -> str:
    """ "Domplein 1, 3512JC Utrecht" from the address parts; else the first parts of `display_name`."""
    address = item.get("address")
    if isinstance(address, dict):
        street = address.get("road") or address.get("pedestrian") or address.get("square")
        if street and address.get("house_number"):
            street = f"{street} {address['house_number']}"
        town = address.get("city") or address.get("town") or address.get("village") or address.get("hamlet")
        if town and address.get("postcode"):
            town = f"{str(address['postcode']).replace(' ', '')} {town}"
        parts = [p for p in (street or item.get("name"), town) if p]
        if parts:
            return ", ".join(str(p) for p in parts)
    parts = [p.strip() for p in str(item["display_name"]).split(",")]
    # Nominatim repeats a name ("Domplein, Domplein, ..."): drop direct repeats
    deduped = [p for i, p in enumerate(parts) if i == 0 or p != parts[i - 1]]
    return ", ".join(deduped[:NOMINATIM_NAME_PARTS])


def _parse_nominatim(data: Any) -> list[GeocodeResult]:
    if not isinstance(data, list):
        raise ExternalServiceError("Nominatim: unexpected answer")
    try:
        # Nominatim sends lat and lon as strings
        results = [
            GeocodeResult(display_name=_short_name(item), lat=float(item["lat"]), lon=float(item["lon"]))
            for item in data
        ]
    except (KeyError, TypeError, ValueError) as exc:
        raise ExternalServiceError(f"Nominatim: unusable result ({exc!r})") from exc
    return _unique(results)


async def search_nominatim(q: str, http: httpx.AsyncClient) -> list[GeocodeResult]:
    """Addresses from Nominatim (rate limited). ExternalServiceError when Nominatim fails."""
    await nominatim_limiter.wait()
    try:
        response = await http.get(
            f"{settings.NOMINATIM_URL.rstrip('/')}/search",
            params={
                "q": q,
                "format": "jsonv2",
                "limit": MAX_RESULTS,
                "addressdetails": 1,
                "accept-language": "nl",
            },
            headers={"User-Agent": settings.OSM_USER_AGENT},
            timeout=TIMEOUT_S,
        )
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Nominatim search failed: %r", exc)
        raise ExternalServiceError("Nominatim failed") from exc
    return _parse_nominatim(data)


async def search_address(q: str, http: httpx.AsyncClient) -> list[GeocodeResult]:
    """At most 5 addresses for `q`, possibly none. PDOK first; Nominatim when PDOK fails or finds nothing
    (an address outside the Netherlands). ExternalServiceError only when both fail."""
    try:
        results = await search_pdok(q, http)
    except ExternalServiceError:
        return await search_nominatim(q, http)
    if results:
        return results
    try:
        return await search_nominatim(q, http)
    except ExternalServiceError:
        # PDOK answered (nothing found); a failing reserve does not turn that into an error
        return []
