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
the API shows it); outside = score >= outdoor_threshold.
The thresholds and weights are game settings (app/services/game_settings_defs.py).
docs/onderdelen/rondjes.md has the same rules.
"""

from dataclasses import dataclass
from typing import Any

from app.services.game_settings_defs import DEFAULT_SETTINGS, GameSettingsValues

# The defaults; the values that count come from the game settings (sprint 6b, passed as `cfg`)
OUTDOOR_THRESHOLD = DEFAULT_SETTINGS.outdoor_threshold
SCORE_DECIMALS = 2

WEIGHT_SATS = DEFAULT_SETTINGS.weight_sats
WEIGHT_WIFI = DEFAULT_SETTINGS.weight_wifi
WEIGHT_TEMP = DEFAULT_SETTINGS.weight_temp
WEIGHT_HUMIDITY = DEFAULT_SETTINGS.weight_humidity

SATS_FULL = DEFAULT_SETTINGS.sats_full
SATS_HALF = DEFAULT_SETTINGS.sats_half
WIFI_WEAK_DBM = DEFAULT_SETTINGS.wifi_weak_dbm
TEMP_MAX_DIFF_C = DEFAULT_SETTINGS.temp_max_diff_c
HUMIDITY_MAX_DIFF = DEFAULT_SETTINGS.humidity_max_diff


@dataclass(frozen=True)
class Weather:
    """The weather of one hour at the play area (Open-Meteo): degrees C and relative humidity in %."""

    temp_c: float | None
    humidity: float | None


def sats_term(gps_sats: int | None, cfg: GameSettingsValues = DEFAULT_SETTINGS) -> float | None:
    if gps_sats is None:
        return None
    if gps_sats >= cfg.sats_full:
        return 1.0
    return 0.5 if gps_sats >= cfg.sats_half else 0.0


def wifi_term(signal: dict[str, Any], cfg: GameSettingsValues = DEFAULT_SETTINGS) -> float | None:
    """Raw signal: a missing `wifi_rssi` is "not measured", `null` is "searched, not visible"."""
    if "wifi_rssi" not in signal:
        return None
    rssi = signal["wifi_rssi"]
    if rssi is None:
        return 1.0
    return 0.5 if rssi < cfg.wifi_weak_dbm else 0.0


def _near(measured: float | None, reference: float | None, max_diff: float) -> float | None:
    if measured is None or reference is None:
        return None
    return 1.0 if abs(measured - reference) <= max_diff else 0.0


def signal_score(
    signal: dict[str, Any], weather: Weather | None, cfg: GameSettingsValues = DEFAULT_SETTINGS
) -> float:
    """The outdoor score of one raw signal (as stored in log_chunks.payload), not rounded."""
    terms = [
        (cfg.weight_sats, sats_term(signal.get("gps_sats"), cfg)),
        (cfg.weight_wifi, wifi_term(signal, cfg)),
        (
            cfg.weight_temp,
            _near(signal.get("temp_c"), weather.temp_c if weather else None, cfg.temp_max_diff_c),
        ),
        (
            cfg.weight_humidity,
            _near(signal.get("humidity"), weather.humidity if weather else None, cfg.humidity_max_diff),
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


def is_outdoor(score: float, cfg: GameSettingsValues = DEFAULT_SETTINGS) -> bool:
    return score >= cfg.outdoor_threshold
