"""Address search via Nominatim (OpenStreetMap). Stores nothing; the result only moves the map.

Nominatim's usage policy: an identifying User-Agent and at most 1 request per second. The shared HTTP helpers
live in `app/services/http.py`.
"""

import logging
from typing import Any

import httpx

from app.core.config import settings
from app.schemas.play_area import GeocodeResult
from app.services.http import ExternalServiceError, RateLimiter

logger = logging.getLogger(__name__)

MAX_RESULTS = 5
TIMEOUT_S = 10.0


nominatim_limiter = RateLimiter(1.0)


def _parse(data: Any) -> list[GeocodeResult]:
    if not isinstance(data, list):
        raise ExternalServiceError("Nominatim: unexpected answer")
    try:
        # Nominatim sends lat and lon as strings
        return [
            GeocodeResult(display_name=item["display_name"], lat=float(item["lat"]), lon=float(item["lon"]))
            for item in data[:MAX_RESULTS]
        ]
    except (KeyError, TypeError, ValueError) as exc:
        raise ExternalServiceError(f"Nominatim: unusable result ({exc})") from exc


async def search_address(q: str, http: httpx.AsyncClient) -> list[GeocodeResult]:
    """At most 5 addresses for `q`, possibly none. Raises ExternalServiceError when Nominatim fails."""
    await nominatim_limiter.wait()
    try:
        response = await http.get(
            f"{settings.NOMINATIM_URL.rstrip('/')}/search",
            params={"q": q, "format": "jsonv2", "limit": MAX_RESULTS, "accept-language": "nl"},
            headers={"User-Agent": settings.OSM_USER_AGENT},
            timeout=TIMEOUT_S,
        )
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("Nominatim search failed: %r", exc)
        raise ExternalServiceError("Nominatim failed") from exc
    return _parse(data)
