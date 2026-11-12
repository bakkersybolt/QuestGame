"""The weather from Open-Meteo per hour (app/services/weather.py): the request, the cache and failures."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime

import httpx
import pytest

from app.core.config import settings
from app.services.outdoor_score import Weather
from app.services.weather import FAILURE_RETRY_S, TIMEOUT_S, WeatherClient

DAY = datetime(2026, 11, 7, tzinfo=UTC)


def hourly_answer(day: str = "2026-11-07", temp: float = 12.0, humidity: float = 80.0) -> dict:
    return {
        "hourly": {
            "time": [f"{day}T{hour:02d}:00" for hour in range(24)],
            "temperature_2m": [temp + hour / 10 for hour in range(24)],
            "relative_humidity_2m": [humidity] * 24,
        }
    }


Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def client() -> Iterator[tuple[WeatherClient, list[httpx.Request], list[Handler]]]:
    """A WeatherClient on a MockTransport; append a handler to `handlers` to answer differently."""
    requests: list[httpx.Request] = []
    handlers: list[Handler] = []

    def dispatch(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if handlers:
            return handlers[-1](request)
        return httpx.Response(200, json=hourly_answer(request.url.params["start_date"]))

    weather = WeatherClient()
    weather.transport = httpx.MockTransport(dispatch)
    yield weather, requests, handlers


async def test_asks_one_day_with_only_the_rounded_center(client):
    weather, requests, _ = client
    result = await weather.hourly(52.090712, 5.121451, [DAY.replace(hour=14, minute=10)])
    assert result == {DAY.replace(hour=14): Weather(temp_c=pytest.approx(13.4), humidity=80.0)}
    [request] = requests
    assert str(request.url).startswith(settings.OPEN_METEO_URL)
    params = dict(request.url.params)
    assert params == {
        "latitude": "52.09",
        "longitude": "5.12",
        "hourly": "temperature_2m,relative_humidity_2m",
        "start_date": "2026-11-07",
        "end_date": "2026-11-07",
        "timezone": "GMT",
    }


async def test_cache_per_hour_and_place(client):
    weather, requests, _ = client
    await weather.hourly(52.09, 5.12, [DAY.replace(hour=14)])
    await weather.hourly(52.0901, 5.1199, [DAY.replace(hour=15), DAY.replace(hour=14, minute=59)])
    assert len(requests) == 1  # the same day and (rounded) place
    await weather.hourly(52.2, 5.12, [DAY.replace(hour=14)])
    await weather.hourly(52.09, 5.12, [datetime(2026, 11, 8, 1, tzinfo=UTC)])
    assert len(requests) == 3


async def test_two_days_are_two_requests(client):
    weather, requests, _ = client
    hours = [datetime(2026, 11, 7, 23, 30, tzinfo=UTC), datetime(2026, 11, 8, 0, 10, tzinfo=UTC)]
    result = await weather.hourly(52.09, 5.12, hours)
    assert len(result) == 2 and len(requests) == 2


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(500, json={"error": True}),
        httpx.Response(400, json={"error": True, "reason": "date out of range"}),
        httpx.Response(200, json={"no": "hourly"}),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"hourly": {"time": ["2026-11-07T00:00"], "temperature_2m": []}}),
    ],
)
async def test_a_failure_gives_no_weather_and_is_not_asked_again_at_once(client, answer):
    weather, requests, handlers = client
    handlers.append(lambda request: answer)
    assert await weather.hourly(52.09, 5.12, [DAY.replace(hour=14)]) == {}
    assert await weather.hourly(52.09, 5.12, [DAY.replace(hour=15)]) == {}
    assert len(requests) == 1


async def test_a_timeout_gives_no_weather(client):
    weather, _, handlers = client

    def timeout(request: httpx.Request) -> httpx.Response:
        assert request.extensions["timeout"]["read"] == TIMEOUT_S
        raise httpx.ReadTimeout("too slow", request=request)

    handlers.append(timeout)
    assert await weather.hourly(52.09, 5.12, [DAY.replace(hour=14)]) == {}


async def test_retries_after_the_failure_window(client, monkeypatch):
    weather, requests, handlers = client
    handlers.append(lambda request: httpx.Response(503))
    now = [1000.0]
    monkeypatch.setattr("app.services.weather.time.monotonic", lambda: now[0])
    assert await weather.hourly(52.09, 5.12, [DAY.replace(hour=14)]) == {}
    handlers.clear()
    now[0] += FAILURE_RETRY_S + 1
    assert len(await weather.hourly(52.09, 5.12, [DAY.replace(hour=14)])) == 1
    assert len(requests) == 2


async def test_hours_without_values_are_left_out(client):
    weather, _, handlers = client
    answer = hourly_answer()
    answer["hourly"]["temperature_2m"][14] = None
    answer["hourly"]["relative_humidity_2m"][14] = None
    answer["hourly"]["relative_humidity_2m"][15] = None
    handlers.append(lambda request: httpx.Response(200, json=answer))
    result = await weather.hourly(52.09, 5.12, [DAY.replace(hour=14), DAY.replace(hour=15)])
    assert result == {DAY.replace(hour=15): Weather(temp_c=pytest.approx(13.5), humidity=None)}


async def test_external_fixtures_dir_never_goes_online(tmp_path, monkeypatch):
    """End-to-end tests (EXTERNAL_FIXTURES_DIR): the fixture transport has no Open-Meteo, so no weather."""
    monkeypatch.setattr(settings, "EXTERNAL_FIXTURES_DIR", str(tmp_path))
    monkeypatch.setattr(settings, "DEBUG", True)
    assert await WeatherClient().hourly(52.09, 5.12, [DAY.replace(hour=14)]) == {}


async def test_reset_empties_the_cache(client):
    weather, requests, _ = client
    await weather.hourly(52.09, 5.12, [DAY])
    weather.reset()
    await weather.hourly(52.09, 5.12, [DAY])
    assert len(requests) == 2
