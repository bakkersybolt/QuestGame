"""Contract of GET /api/v1/metrics/now and /metrics/timeline (owner: track B, sprint 6b).

Foundation: the stubs answer 501 and validate their query (422 per the error code table); track B replaces the
501 tests with the real answers."""

from datetime import UTC, datetime, timedelta

import pytest

from app.schemas.metrics import Resolution, default_resolution

NOW = "/api/v1/metrics/now"
TIMELINE = "/api/v1/metrics/timeline"
PERIOD = {"from": "2026-11-14T12:00:00Z", "to": "2026-11-14T13:00:00Z"}


async def test_now_is_not_built_yet(client):
    assert (await client.get(NOW)).status_code == 501


async def test_timeline_is_not_built_yet(client):
    assert (await client.get(TIMELINE, params=PERIOD)).status_code == 501


@pytest.mark.parametrize("params", [{}, {**PERIOD, "resolution": "week"}, {"from": "gisteren", "to": "x"}])
async def test_timeline_refuses_a_wrong_query(client, params):
    assert (await client.get(TIMELINE, params=params)).status_code == 422


@pytest.mark.parametrize(
    ("hours", "resolution"),
    [
        (1, "minute"),
        (24, "minute"),
        (25, "15m"),
        (24 * 7, "15m"),
        (24 * 8, "hour"),
        (24 * 31, "hour"),
        (24 * 32, "day"),
    ],
)
def test_default_resolution(hours, resolution):
    start = datetime(2026, 11, 1, tzinfo=UTC)
    assert default_resolution(start, start + timedelta(hours=hours)) == Resolution(resolution)
