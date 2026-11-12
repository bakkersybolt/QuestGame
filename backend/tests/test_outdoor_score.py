"""The outdoor score per signal and per minute (app/services/outdoor_score.py), and the sample log."""

import pytest

from app.services.outdoor_score import Weather, is_outdoor, minute_score, signal_score
from tests.fixtures.log_chunks import make_fixtures

WEATHER = Weather(temp_c=12.0, humidity=80.0)


@pytest.mark.parametrize(
    ("place", "with_weather", "without_weather"),
    [("indoor", 0.0, 0.0), ("outdoor", 1.0, 1.0), ("doorstep", 0.65, 0.5)],
)
def test_places_of_the_sample_log(place, with_weather, without_weather):
    signal = {"t": 0, **make_fixtures.PLACES[place]}
    assert minute_score([signal_score(signal, WEATHER)]) == with_weather
    assert minute_score([signal_score(signal, None)]) == without_weather


@pytest.mark.parametrize(("sats", "term"), [(0, 0.0), (2, 0.0), (3, 0.5), (5, 0.5), (6, 1.0), (12, 1.0)])
def test_satellite_term(sats, term):
    # Only satellites and a strong home wifi (term 0): the score is half the satellite term
    signal = {"t": 0, "gps_sats": sats, "wifi_rssi": -40}
    assert signal_score(signal, None) == pytest.approx(0.5 * term)


@pytest.mark.parametrize(("rssi", "term"), [(None, 1.0), (-81, 0.5), (-80, 0.0), (-50, 0.0)])
def test_wifi_term(rssi, term):
    signal = {"t": 0, "gps_sats": 0, "wifi_rssi": rssi}
    assert signal_score(signal, None) == pytest.approx(0.5 * term)


def test_wifi_not_measured_drops_out():
    """`wifi_rssi` left out = not measured: only the satellites count (not "not visible")."""
    assert signal_score({"t": 0, "gps_sats": 8}, None) == 1.0
    assert signal_score({"t": 0, "gps_sats": 0}, None) == 0.0


def test_weather_terms_with_their_weights():
    base = {"t": 0, "gps_sats": 0, "wifi_rssi": -40}
    assert signal_score({**base, "temp_c": 14.9, "humidity": 95.0}, WEATHER) == pytest.approx(0.3)
    assert signal_score({**base, "temp_c": 15.1, "humidity": 95.0}, WEATHER) == pytest.approx(0.1)
    assert signal_score({**base, "temp_c": 15.1, "humidity": 95.1}, WEATHER) == 0.0


def test_missing_weather_value_rescales_the_rest():
    signal = {"t": 0, "gps_sats": 8, "wifi_rssi": None, "temp_c": 30.0, "humidity": 80.0}
    # No temperature from Open-Meteo: 0.35 + 0.35 + 0.1 of 0.8
    assert signal_score(signal, Weather(temp_c=None, humidity=80.0)) == pytest.approx(1.0)
    # With temperature: the temperature term is 0
    assert signal_score(signal, WEATHER) == pytest.approx(0.8)


def test_nothing_measured_scores_zero():
    assert signal_score({"t": 0}, WEATHER) == 0.0


def test_minute_score_is_the_rounded_mean_and_none_without_signals():
    assert minute_score([1.0, 0.0, 0.5]) == 0.5
    assert minute_score([0.333333]) == 0.33
    assert minute_score([]) is None


def test_outdoor_threshold():
    assert is_outdoor(0.5) and not is_outdoor(0.49)
