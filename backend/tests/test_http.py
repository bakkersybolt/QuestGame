"""Shared HTTP helpers: the fixture transport of EXTERNAL_FIXTURES_DIR (e2e) answers known URLs from files and
never goes online; it only works with DEBUG on."""

import httpx
import pytest

from app.core.config import settings
from app.services import http as http_helpers
from tests.factories import FIXTURES_DIR, OVERPASS_MEENSCHARWEG, PDOK_SAMPLE


async def _client_from_dependency() -> tuple[httpx.AsyncClient, object]:
    generator = http_helpers.get_http_client()
    return await anext(generator), generator


async def test_fixture_dir_answers_known_services(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "EXTERNAL_FIXTURES_DIR", str(FIXTURES_DIR))
    client, generator = await _client_from_dependency()
    overpass = await client.post(settings.OVERPASS_URLS[1], data={"data": "[out:json];"})
    pdok = await client.get(settings.PDOK_LOCATIESERVER_URL, params={"q": "Meenscharweg 39"})
    nominatim = await client.get(f"{settings.NOMINATIM_URL}/search")
    other = await client.get("https://example.org/")
    await generator.aclose()
    assert (overpass.status_code, overpass.json()) == (200, OVERPASS_MEENSCHARWEG)
    assert (pdok.status_code, pdok.json()) == (200, PDOK_SAMPLE)
    # No nominatim.json in the directory, and unknown hosts are never fetched
    assert (nominatim.status_code, other.status_code) == (503, 503)


def test_fixture_dir_is_ignored_without_debug(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "EXTERNAL_FIXTURES_DIR", str(FIXTURES_DIR))
    assert http_helpers.fixtures_dir() == FIXTURES_DIR
    monkeypatch.setattr(settings, "DEBUG", False)
    assert http_helpers.fixtures_dir() is None


def test_overpass_urls_default_to_overpass_url_with_a_reserve():
    assert settings.OVERPASS_URLS == [settings.OVERPASS_URL, "https://overpass.kumi.systems/api/interpreter"]
