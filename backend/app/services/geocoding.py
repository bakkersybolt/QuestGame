"""Address search via Nominatim (OpenStreetMap). Stores nothing; the result only moves the map.

Nominatim's usage policy: an identifying User-Agent and at most 1 request per second. Also home of the shared
HTTP client dependency for the OpenStreetMap services, so tests can swap it for an `httpx.MockTransport`.
"""

import asyncio
import logging
import time
from collections.abc import AsyncIterator
from typing import Annotated, Any

import httpx
from fastapi import Depends

from app.core.config import settings
from app.schemas.play_area import GeocodeResult

logger = logging.getLogger(__name__)

MAX_RESULTS = 5
TIMEOUT_S = 10.0


class ExternalServiceError(Exception):
    """Nominatim or Overpass failed, timed out or answered something unusable (the endpoint answers 502)."""


async def get_http_client() -> AsyncIterator[httpx.AsyncClient]:
    """An HTTP client for the OpenStreetMap services; overridden in the tests, which never go online."""
    async with httpx.AsyncClient(headers={"User-Agent": settings.OSM_USER_AGENT}) as client:
        yield client


HttpClient = Annotated[httpx.AsyncClient, Depends(get_http_client)]


class RateLimiter:
    """At most one call per `min_interval_s`, for all callers together; later callers wait their turn."""

    def __init__(self, min_interval_s: float) -> None:
        self.min_interval_s = min_interval_s
        self._lock = asyncio.Lock()
        self._last = -float("inf")

    async def wait(self) -> None:
        async with self._lock:
            delay = self._last + self.min_interval_s - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            self._last = time.monotonic()

    def reset(self) -> None:
        self._lock = asyncio.Lock()
        self._last = -float("inf")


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
