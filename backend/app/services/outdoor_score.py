"""The outdoor score (sprint 6): how likely a moment of the log was outside, 0-1. Pure functions, no I/O.

Per signal (one every 10 s in a log chunk) four terms, each 0, 0.5 or 1:

| Term | 1 | 0.5 | 0 | Weight |
| :--- | :--- | :--- | :--- | :--- |
| satellites (`gps_sats`) | >= 6 | 3-5 | < 3 | 0.35 |
| home wifi (`wifi_rssi`) | not visible (`null`) | < -80 dBm | stronger | 0.35 |
| temperature vs Open-Meteo | within 3 degrees C | | further | 0.2 |
| humidity vs Open-Meteo | within 15 points | | further | 0.1 |

A term without a value (not measured, or no weather for that hour) drops out and the weights of the other
terms are scaled up to a total of 1. Without weather that gives 0.5 satellites + 0.5 wifi (build plan,
"Buiten-score"). No term at all scores 0. A minute scores the mean of its signals, rounded to 2 decimals (as
the API shows it); outside = score >= OUTDOOR_THRESHOLD. docs/onderdelen/rondjes.md has the same rules.
"""

from dataclasses import dataclass
from typing import Any

OUTDOOR_THRESHOLD = 0.5
SCORE_DECIMALS = 2

WEIGHT_SATS = 0.35
WEIGHT_WIFI = 0.35
WEIGHT_TEMP = 0.2
WEIGHT_HUMIDITY = 0.1

SATS_FULL = 6
SATS_HALF = 3
WIFI_WEAK_DBM = -80
TEMP_MAX_DIFF_C = 3.0
HUMIDITY_MAX_DIFF = 15.0


@dataclass(frozen=True)
class Weather:
    """The weather of one hour at the play area (Open-Meteo): degrees C and relative humidity in %."""

    temp_c: float | None
    humidity: float | None


def sats_term(gps_sats: int | None) -> float | None:
    if gps_sats is None:
        return None
    if gps_sats >= SATS_FULL:
        return 1.0
    return 0.5 if gps_sats >= SATS_HALF else 0.0


def wifi_term(signal: dict[str, Any]) -> float | None:
    """Raw signal: a missing `wifi_rssi` is "not measured", `null` is "searched, not visible"."""
    if "wifi_rssi" not in signal:
        return None
    rssi = signal["wifi_rssi"]
    if rssi is None:
        return 1.0
    return 0.5 if rssi < WIFI_WEAK_DBM else 0.0


def _near(measured: float | None, reference: float | None, max_diff: float) -> float | None:
    if measured is None or reference is None:
        return None
    return 1.0 if abs(measured - reference) <= max_diff else 0.0


def signal_score(signal: dict[str, Any], weather: Weather | None) -> float:
    """The outdoor score of one raw signal (as stored in log_chunks.payload), not rounded."""
    terms = [
        (WEIGHT_SATS, sats_term(signal.get("gps_sats"))),
        (WEIGHT_WIFI, wifi_term(signal)),
        (WEIGHT_TEMP, _near(signal.get("temp_c"), weather.temp_c if weather else None, TEMP_MAX_DIFF_C)),
        (
            WEIGHT_HUMIDITY,
            _near(signal.get("humidity"), weather.humidity if weather else None, HUMIDITY_MAX_DIFF),
        ),
    ]
    known = [(weight, value) for weight, value in terms if value is not None]
    total = sum(weight for weight, _ in known)
    if total == 0:
        return 0.0
    return sum(weight * value for weight, value in known) / total


def minute_score(scores: list[float]) -> float | None:
    """The mean of the signal scores of one minute, rounded to 2 decimals; None without signals."""
    if not scores:
        return None
    return round(sum(scores) / len(scores), SCORE_DECIMALS)


def is_outdoor(score: float) -> bool:
    return score >= OUTDOOR_THRESHOLD
