"""Shared HTTP helpers for the external services (PDOK, Nominatim, Overpass).

- `ExternalServiceError`: a service failed, timed out or answered something unusable (502).
- `get_http_client` / `HttpClient`: the FastAPI dependency; tests swap it for an `httpx.MockTransport`.
- `RateLimiter`: at most one call per interval (Nominatim's usage policy).
- `EXTERNAL_FIXTURES_DIR` (only with `DEBUG` on): the client answers known URLs from files in that
  directory and never goes online. For the end-to-end tests (Playwright).
"""

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import Depends

from app.core.config import settings

logger = logging.getLogger(__name__)


class ExternalServiceError(Exception):
    """An external service failed, timed out or answered something unusable (the endpoint answers 502)."""


# File in EXTERNAL_FIXTURES_DIR per service; a missing file answers 503 (the service "fails")
FIXTURE_FILES = {
    "overpass": "osm_raw.json",
    "pdok": "pdok_locatieserver.json",
    "nominatim": "nominatim.json",
}


def _service_for(url: httpx.URL) -> str | None:
    """Which known service a URL belongs to, by comparing with the configured base URLs."""
    text = str(url)
    if any(text.startswith(base) for base in settings.OVERPASS_URLS):
        return "overpass"
    if text.startswith(settings.PDOK_LOCATIESERVER_URL):
        return "pdok"
    if text.startswith(settings.NOMINATIM_URL.rstrip("/")):
        return "nominatim"
    return None


def fixture_transport(directory: Path) -> httpx.MockTransport:
    """A transport that answers the known services from JSON files in `directory`; anything else is 503."""

    def handle(request: httpx.Request) -> httpx.Response:
        service = _service_for(request.url)
        path = directory / FIXTURE_FILES[service] if service else None
        if path is None or not path.is_file():
            logger.warning("EXTERNAL_FIXTURES_DIR: no fixture for %s %s", request.method, request.url)
            return httpx.Response(503, json={"error": "no fixture"})
        return httpx.Response(200, json=json.loads(path.read_text(encoding="utf-8")))

    return httpx.MockTransport(handle)


def fixtures_dir() -> Path | None:
    """The fixture directory if it is set and allowed (DEBUG on); never in production."""
    if not settings.EXTERNAL_FIXTURES_DIR:
        return None
    if not settings.DEBUG:
        logger.warning("EXTERNAL_FIXTURES_DIR is ignored because DEBUG is off")
        return None
    return Path(settings.EXTERNAL_FIXTURES_DIR)


async def get_http_client() -> AsyncIterator[httpx.AsyncClient]:
    """An HTTP client for the external services; overridden in the tests, which never go online."""
    directory = fixtures_dir()
    transport = fixture_transport(directory) if directory is not None else None
    async with httpx.AsyncClient(
        headers={"User-Agent": settings.OSM_USER_AGENT}, transport=transport
    ) as client:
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
