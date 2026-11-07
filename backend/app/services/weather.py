"""The weather per hour from Open-Meteo (sprint 6), for the outdoor score (app/services/outdoor_score.py).

- Privacy: only the center of the play area goes out, rounded to 2 decimals (~1 km).
- One request per day and place (`hourly=temperature_2m,relative_humidity_2m`, UTC), cached per hour and
  place for as long as the backend runs. A failure (error, timeout of 10 s, unusable answer) is no error:
  those hours have no weather and the score uses only satellites and wifi. A failed day is not asked again
  for FAILURE_RETRY_S, so a broken Open-Meteo never slows down every incoming log chunk.
- With EXTERNAL_FIXTURES_DIR (DEBUG, end-to-end tests) it never goes online: the fixture transport answers
  503 for Open-Meteo, so the score runs without weather.
- Tests set `weather_client.transport` to an `httpx.MockTransport` (`reset()` clears the cache).
"""

import logging
import time
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta

import httpx

from app.core.config import settings
from app.services.http import fixture_transport, fixtures_dir
from app.services.outdoor_score import Weather

logger = logging.getLogger(__name__)

TIMEOUT_S = 10.0
FAILURE_RETRY_S = 300.0
COORD_DECIMALS = 2
# A safety limit for a backend that runs for months: the cache is emptied above this many hours
MAX_CACHED_HOURS = 24 * 400

Place = tuple[float, float]


def hour_of(moment: datetime) -> datetime:
    """The whole UTC hour a moment falls in (the cache key)."""
    return moment.astimezone(UTC).replace(minute=0, second=0, microsecond=0)


def rounded_place(lat: float, lon: float) -> Place:
    return round(lat, COORD_DECIMALS), round(lon, COORD_DECIMALS)


def _parse(data: object) -> dict[datetime, Weather]:
    """Open-Meteo's `hourly` block -> weather per UTC hour. ValueError when it is unusable."""
    if not isinstance(data, dict) or not isinstance(data.get("hourly"), dict):
        raise ValueError("no hourly block")
    hourly = data["hourly"]
    times, temps, humidities = (hourly.get(key) for key in ("time", "temperature_2m", "relative_humidity_2m"))
    if not (isinstance(times, list) and isinstance(temps, list) and isinstance(humidities, list)):
        raise ValueError("hourly misses time, temperature_2m or relative_humidity_2m")
    if not len(times) == len(temps) == len(humidities):
        raise ValueError("hourly lists of different length")
    result: dict[datetime, Weather] = {}
    for stamp, temp, humidity in zip(times, temps, humidities, strict=True):
        moment = datetime.fromisoformat(str(stamp)).replace(tzinfo=UTC)
        temp_c = float(temp) if isinstance(temp, int | float) else None
        humidity_pct = float(humidity) if isinstance(humidity, int | float) else None
        if temp_c is not None or humidity_pct is not None:
            result[moment] = Weather(temp_c=temp_c, humidity=humidity_pct)
    return result


class WeatherClient:
    def __init__(self) -> None:
        # None = the real network (or the fixture transport with EXTERNAL_FIXTURES_DIR)
        self.transport: httpx.AsyncBaseTransport | None = None
        self._hours: dict[tuple[Place, datetime], Weather | None] = {}
        self._failed_until: dict[tuple[Place, date], float] = {}

    def reset(self) -> None:
        self._hours.clear()
        self._failed_until.clear()

    def _transport(self) -> httpx.AsyncBaseTransport | None:
        if self.transport is not None:
            return self.transport
        directory = fixtures_dir()
        return fixture_transport(directory) if directory is not None else None

    async def _fetch_day(self, place: Place, day: date) -> bool:
        """Fills the cache with the 24 hours of `day`; False when Open-Meteo failed."""
        key = (place, day)
        if self._failed_until.get(key, 0.0) > time.monotonic():
            return False
        params: dict[str, str | float] = {
            "latitude": place[0],
            "longitude": place[1],
            "hourly": "temperature_2m,relative_humidity_2m",
            "start_date": day.isoformat(),
            "end_date": day.isoformat(),
            "timezone": "GMT",
        }
        try:
            async with httpx.AsyncClient(transport=self._transport(), timeout=TIMEOUT_S) as http:
                response = await http.get(settings.OPEN_METEO_URL, params=params)
                response.raise_for_status()
                hours = _parse(response.json())
        except (httpx.HTTPError, ValueError) as error:
            logger.warning(
                "Geen weer van Open-Meteo voor %s: %s", day.isoformat(), str(error) or type(error).__name__
            )
            self._failed_until[key] = time.monotonic() + FAILURE_RETRY_S
            return False
        if len(self._hours) > MAX_CACHED_HOURS:
            self._hours.clear()
        start = datetime(day.year, day.month, day.day, tzinfo=UTC)
        for offset in range(24):
            moment = start + timedelta(hours=offset)
            self._hours[(place, moment)] = hours.get(moment)
        return True

    async def hourly(self, lat: float, lon: float, hours: Iterable[datetime]) -> dict[datetime, Weather]:
        """The weather of each asked hour at (lat, lon); an hour without weather is left out."""
        place = rounded_place(lat, lon)
        wanted = sorted({hour_of(moment) for moment in hours})
        for day in sorted({moment.date() for moment in wanted}):
            if any((place, moment) not in self._hours for moment in wanted if moment.date() == day):
                await self._fetch_day(place, day)
        result: dict[datetime, Weather] = {}
        for moment in wanted:
            weather = self._hours.get((place, moment))
            if weather is not None:
                result[moment] = weather
        return result


weather_client = WeatherClient()
