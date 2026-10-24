"""Address search via Nominatim, always mocked with `httpx.MockTransport` (never a real request)."""

import json

import httpx
import pytest

from app.core.config import settings
from app.services import geocoding
from app.services.geocoding import ExternalServiceError, RateLimiter, nominatim_limiter, search_address
from tests.factories import NOMINATIM_SAMPLE


@pytest.fixture(autouse=True)
def fresh_limiter():
    nominatim_limiter.reset()
    yield
    nominatim_limiter.reset()


def mock_client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_search_sends_the_policy_params_and_parses_strings():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=NOMINATIM_SAMPLE)

    async with mock_client(handler) as http:
        results = await search_address("Domplein Utrecht", http)

    assert [r.display_name for r in results] == [item["display_name"] for item in NOMINATIM_SAMPLE]
    assert results[0].lat == pytest.approx(52.0907374)
    assert results[0].lon == pytest.approx(5.1214209)

    (request,) = seen
    assert str(request.url).startswith(f"{settings.NOMINATIM_URL}/search")
    assert request.url.params["q"] == "Domplein Utrecht"
    assert request.url.params["format"] == "jsonv2"
    assert request.url.params["limit"] == "5"
    assert request.url.params["accept-language"] == "nl"
    assert request.headers["User-Agent"] == settings.OSM_USER_AGENT
    assert request.extensions["timeout"]["read"] == geocoding.TIMEOUT_S == 10.0


async def test_at_most_five_results_and_empty_is_fine():
    many = [{**NOMINATIM_SAMPLE[0], "place_id": i} for i in range(8)]
    async with mock_client(lambda _: httpx.Response(200, json=many)) as http:
        assert len(await search_address("Domplein", http)) == 5
    nominatim_limiter.reset()
    async with mock_client(lambda _: httpx.Response(200, json=[])) as http:
        assert await search_address("Nergensland", http) == []


def _timeout(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("too slow", request=request)


def _connect_error(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("no network", request=request)


@pytest.mark.parametrize(
    "handler",
    [
        lambda _: httpx.Response(500, text="oops"),
        lambda _: httpx.Response(429, text="slow down"),
        lambda _: httpx.Response(200, text="<html>not json</html>"),
        lambda _: httpx.Response(200, json={"error": "unexpected"}),
        lambda _: httpx.Response(200, json=[{"display_name": "Zonder positie"}]),
        lambda _: httpx.Response(200, content=json.dumps([{"display_name": "x", "lat": "a", "lon": "b"}])),
        _timeout,
        _connect_error,
    ],
    ids=["500", "429", "no-json", "not-a-list", "no-lat", "bad-lat", "timeout", "connect"],
)
async def test_failures_raise_external_service_error(handler):
    async with mock_client(handler) as http:
        with pytest.raises(ExternalServiceError):
            await search_address("Domplein", http)


async def test_limiter_waits_until_a_second_has_passed(monkeypatch):
    clock = [100.0]
    slept: list[float] = []

    async def fake_sleep(delay: float) -> None:
        slept.append(delay)
        clock[0] += delay

    monkeypatch.setattr(geocoding.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(geocoding.asyncio, "sleep", fake_sleep)

    limiter = RateLimiter(1.0)
    await limiter.wait()
    assert slept == []
    clock[0] += 0.25
    await limiter.wait()
    assert slept == [pytest.approx(0.75)]
    clock[0] += 5
    await limiter.wait()
    assert len(slept) == 1


async def test_search_uses_the_limiter(monkeypatch):
    calls: list[str] = []

    async def fake_wait() -> None:
        calls.append("wait")

    monkeypatch.setattr(nominatim_limiter, "wait", fake_wait)
    async with mock_client(lambda _: httpx.Response(200, json=[])) as http:
        await search_address("Domplein", http)
    assert calls == ["wait"]
