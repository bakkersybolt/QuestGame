"""Address search via PDOK and Nominatim, always mocked with `httpx.MockTransport` (never a real request)."""

import json

import httpx
import pytest

from app.core.config import settings
from app.services import geocoding
from app.services import http as http_helpers
from app.services.geocoding import nominatim_limiter, search_address, search_nominatim, search_pdok
from app.services.http import ExternalServiceError, RateLimiter
from tests.factories import MEENSCHARWEG_ADDRESS, MEENSCHARWEG_BASE, NOMINATIM_SAMPLE, PDOK_SAMPLE


def mock_client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_search_sends_the_policy_params_and_parses_strings():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=NOMINATIM_SAMPLE)

    async with mock_client(handler) as http:
        results = await search_nominatim("Domplein Utrecht", http)

    # Without address parts: the first three parts of display_name
    assert [r.display_name for r in results] == [
        "Domplein, Binnenstad, Utrecht",
        "Lange Smeestraat, Utrecht, Nederland",
    ]
    assert results[0].lat == pytest.approx(52.0907374)
    assert results[0].lon == pytest.approx(5.1214209)

    (request,) = seen
    assert str(request.url).startswith(f"{settings.NOMINATIM_URL}/search")
    assert request.url.params["q"] == "Domplein Utrecht"
    assert request.url.params["format"] == "jsonv2"
    assert request.url.params["limit"] == "5"
    assert request.url.params["addressdetails"] == "1"
    assert request.url.params["accept-language"] == "nl"
    assert request.headers["User-Agent"] == settings.OSM_USER_AGENT
    assert request.extensions["timeout"]["read"] == geocoding.TIMEOUT_S == 10.0


async def test_at_most_five_results_and_empty_is_fine():
    many = [{**NOMINATIM_SAMPLE[0], "place_id": i, "display_name": f"Plek {i}"} for i in range(8)]
    async with mock_client(lambda _: httpx.Response(200, json=many)) as http:
        assert len(await search_nominatim("Domplein", http)) == 5
    nominatim_limiter.reset()
    async with mock_client(lambda _: httpx.Response(200, json=[])) as http:
        assert await search_nominatim("Nergensland", http) == []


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
            await search_nominatim("Domplein", http)


async def test_limiter_waits_until_a_second_has_passed(monkeypatch):
    clock = [100.0]
    slept: list[float] = []

    async def fake_sleep(delay: float) -> None:
        slept.append(delay)
        clock[0] += delay

    monkeypatch.setattr(http_helpers.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(http_helpers.asyncio, "sleep", fake_sleep)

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
        await search_nominatim("Domplein", http)
    assert calls == ["wait"]


# --- Short, unique Nominatim names (todo adresresultaten-dubbel-en-lang) -----------------------------

LONG_DOMPLEIN = (
    "Domplein, Domplein, Neude, Janskerkhof, Binnenstad City- En Winkelgebied, Binnenstad, Utrecht, "
    "Nederland, 3512 JE, Nederland"
)


async def test_nominatim_names_from_address_parts_and_no_duplicates():
    data = [
        {
            "lat": "52.0907",
            "lon": "5.1214",
            "display_name": LONG_DOMPLEIN,
            "address": {"square": "Domplein", "house_number": "9", "postcode": "3512 JE", "city": "Utrecht"},
        },
        # Same address once more (Nominatim gives a node and a way): merged
        {
            "lat": "52.09071",
            "lon": "5.12141",
            "display_name": LONG_DOMPLEIN,
            "address": {"square": "Domplein", "house_number": "9", "postcode": "3512 JE", "city": "Utrecht"},
        },
        # No usable address parts: repeated parts dropped, at most three
        {"lat": "52.09", "lon": "5.12", "display_name": LONG_DOMPLEIN},
    ]
    async with mock_client(lambda _: httpx.Response(200, json=data)) as http:
        results = await search_nominatim("Domplein", http)
    assert [r.display_name for r in results] == ["Domplein 9, 3512JE Utrecht", "Domplein, Neude, Janskerkhof"]
    assert all(len(r.display_name) < 60 for r in results)


# --- PDOK Locatieserver ------------------------------------------------------------------------------


async def test_pdok_sends_the_params_and_parses_the_points():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=PDOK_SAMPLE)

    async with mock_client(handler) as http:
        results = await search_pdok("Meenscharweg 39", http)

    assert [(r.display_name, r.lat, r.lon) for r in results] == [
        (MEENSCHARWEG_ADDRESS, *MEENSCHARWEG_BASE),
        ("Meenscharweg 37, 8467SC Vegelinsoord", 52.9851, 5.8629),
    ]
    (request,) = seen
    assert str(request.url).startswith(settings.PDOK_LOCATIESERVER_URL)
    assert request.url.params["q"] == "Meenscharweg 39"
    assert request.url.params["fq"] == "type:adres"
    assert request.url.params["rows"] == "5"
    assert request.extensions["timeout"]["read"] == geocoding.TIMEOUT_S


async def test_pdok_merges_duplicate_names():
    doc = PDOK_SAMPLE["response"]["docs"][0]
    data = {"response": {"docs": [doc, doc, {**doc, "weergavenaam": doc["weergavenaam"].upper()}]}}
    async with mock_client(lambda _: httpx.Response(200, json=data)) as http:
        assert len(await search_pdok("Meenscharweg", http)) == 1


@pytest.mark.parametrize(
    "handler",
    [
        lambda _: httpx.Response(500, text="oops"),
        lambda _: httpx.Response(200, text="not json"),
        lambda _: httpx.Response(200, json=[]),
        lambda _: httpx.Response(200, json={"response": {"docs": [{"weergavenaam": "x"}]}}),
        lambda _: httpx.Response(
            200, json={"response": {"docs": [{"weergavenaam": "x", "centroide_ll": "POINT(a b)"}]}}
        ),
        _timeout,
    ],
    ids=["500", "no-json", "not-a-dict", "no-point", "bad-point", "timeout"],
)
async def test_pdok_failures_raise_external_service_error(handler):
    async with mock_client(handler) as http:
        with pytest.raises(ExternalServiceError):
            await search_pdok("Meenscharweg", http)


def _route(pdok, nominatim):
    def handler(request: httpx.Request) -> httpx.Response:
        return pdok(request) if request.url.host == "api.pdok.nl" else nominatim(request)

    return handler


def _nominatim_ok(_: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json=NOMINATIM_SAMPLE)


def _unreachable(request: httpx.Request) -> httpx.Response:
    raise AssertionError(f"unexpected request to {request.url}")


async def test_search_address_uses_pdok_first():
    async with mock_client(_route(lambda _: httpx.Response(200, json=PDOK_SAMPLE), _unreachable)) as http:
        results = await search_address("Meenscharweg 39", http)
    assert results[0].display_name == MEENSCHARWEG_ADDRESS


@pytest.mark.parametrize(
    "pdok",
    [
        lambda _: httpx.Response(503, text="down"),
        lambda _: httpx.Response(200, json={"response": {"docs": []}}),
    ],
    ids=["pdok-fails", "pdok-finds-nothing"],
)
async def test_search_address_falls_back_to_nominatim(pdok):
    async with mock_client(_route(pdok, _nominatim_ok)) as http:
        results = await search_address("Domplein Utrecht", http)
    assert results[0].display_name == "Domplein, Binnenstad, Utrecht"


async def test_search_address_fails_only_when_both_fail():
    down = lambda _: httpx.Response(503, text="down")  # noqa: E731 - a tiny handler, used twice
    async with mock_client(_route(down, down)) as http:
        with pytest.raises(ExternalServiceError):
            await search_address("Domplein", http)


async def test_search_address_empty_pdok_and_failing_nominatim_is_empty():
    """PDOK answered (nothing found): a failing reserve does not make that an error."""
    empty = lambda _: httpx.Response(200, json={"response": {"docs": []}})  # noqa: E731 - tiny handler
    async with mock_client(_route(empty, lambda _: httpx.Response(503))) as http:
        assert await search_address("Nergensland", http) == []
