"""Minute values (app/services/sensor_minutes.py): per chunk, duplicates, order, rebuild, rescore, the CLI."""

import json
import random
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from sqlalchemy import delete, select

from app.cli import rebuild_sensor_minutes
from app.iot import contract
from app.models.device import Device
from app.models.sensor_minute import SensorMinute
from app.services import sensor_minutes
from app.services.game_settings_defs import DEFAULT_SETTINGS
from app.services.log_sync import store_chunk
from app.services.weather import weather_client
from tests.factories import load_expected_outings, load_log_chunks, make_device, make_play_area

NOW = datetime(2026, 11, 7, 18, 0, tzinfo=UTC)
WEATHER = load_expected_outings()["weather"]


@pytest.fixture
def open_meteo():
    def answer(request: httpx.Request) -> httpx.Response:
        day = request.url.params["start_date"]
        return httpx.Response(
            200,
            json={
                "hourly": {
                    "time": [f"{day}T{hour:02d}:00" for hour in range(24)],
                    "temperature_2m": [WEATHER["temp_c"]] * 24,
                    "relative_humidity_2m": [WEATHER["humidity"]] * 24,
                }
            },
        )

    weather_client.reset()
    weather_client.transport = httpx.MockTransport(answer)
    yield
    weather_client.transport = None
    weather_client.reset()


async def store(db, device: Device, raw: dict[str, Any]) -> None:
    chunk = contract.LogChunk.model_validate(raw)
    await store_chunk(db, device, chunk, json.loads(json.dumps(raw)), NOW)


async def store_all(db, device: Device, chunks: list[dict[str, Any]]) -> None:
    for raw in chunks:
        await store(db, device, raw)


async def snapshot(db) -> dict[datetime, tuple[Any, ...]]:
    rows = (
        await db.scalars(
            select(SensorMinute).order_by(SensorMinute.minute).execution_options(populate_existing=True)
        )
    ).all()
    return {
        row.minute.replace(tzinfo=UTC): (
            row.device_pk,
            row.activity,
            row.steps,
            row.values,
            row.outdoor_score,
            row.weather,
        )
        for row in rows
    }


def test_summarise_counts_and_values():
    lines = sensor_minutes.LogLines(
        seconds={120: ("s", 0), 121: ("w", 2), 122: ("r", 4), 180: ("w", 1)},
        signals=[
            (120, {"t": 0, "gps_sats": 2, "wifi_rssi": -50, "battery_pct": 80}),
            (121, {"t": 1, "gps_sats": 8, "wifi_rssi": None}),
        ],
    )
    [first, second] = sensor_minutes.summarise(lines, {}, DEFAULT_SETTINGS).values()
    assert first["activity"] == {"s": 1, "w": 1, "r": 1}
    assert first["steps"] == 6
    assert first["values"]["steps"] == {"avg": 2.0, "min": 0.0, "max": 4.0}
    assert first["values"]["gps_sats"] == {"avg": 5.0, "min": 2.0, "max": 8.0}
    # null = "not visible" is not a number
    assert first["values"]["wifi_rssi"] == {"avg": -50.0, "min": -50.0, "max": -50.0}
    assert first["values"]["temp_c"] is None
    assert first["outdoor_score"] is not None
    assert first["weather"] is None
    # A minute without signals has no score (no carry-forward)
    assert second["outdoor_score"] is None
    assert second["values"]["battery_pct"] is None


async def test_chunks_fill_the_minutes(db, open_meteo):
    await make_play_area(db)
    device = await make_device(db)
    chunks = load_log_chunks("afternoon")
    await store_all(db, device, chunks)
    minutes = await snapshot(db)
    total = sum(len(raw["activity"]) for raw in chunks)
    assert sum(sum(row[1].values()) for row in minutes.values()) <= total
    assert sum(row[2] for row in minutes.values()) == sum(sum(raw["steps"]) for raw in chunks)
    assert all(minute.second == 0 for minute in minutes)
    assert all(
        row[5] == {"temp_c": WEATHER["temp_c"], "humidity": WEATHER["humidity"]} for row in minutes.values()
    )
    assert any(
        row[4] is not None and row[4] >= DEFAULT_SETTINGS.outdoor_threshold for row in minutes.values()
    )


async def test_duplicate_chunk_gives_the_same_minutes(db):
    device = await make_device(db)
    chunks = load_log_chunks("afternoon")
    await store_all(db, device, chunks)
    once = await snapshot(db)
    await store_all(db, device, chunks[:5])
    assert await snapshot(db) == once


async def test_order_of_chunks_does_not_matter(db):
    device = await make_device(db)
    chunks = load_log_chunks("afternoon")
    await store_all(db, device, chunks)
    in_order = await snapshot(db)
    await db.execute(delete(SensorMinute))
    from app.models.log import LogChunk, LogSession

    await db.execute(delete(LogChunk))
    await db.execute(delete(LogSession))
    await db.commit()
    shuffled = chunks[:]
    random.Random(7).shuffle(shuffled)
    await store_all(db, device, shuffled)
    assert await snapshot(db) == in_order


async def test_rebuild_equals_incremental(db):
    device = await make_device(db)
    await store_all(db, device, load_log_chunks("afternoon"))
    incremental = await snapshot(db)
    await db.execute(delete(SensorMinute))
    await db.commit()
    count = await sensor_minutes.rebuild(db, device.id, DEFAULT_SETTINGS)
    await db.commit()
    assert count == len(incremental)
    assert await snapshot(db) == incremental
    # An unknown device rebuilds nothing
    assert await sensor_minutes.rebuild(db, device.id + 99, DEFAULT_SETTINGS) == 0


async def test_session_without_clock_time_has_no_minutes_until_it_gets_one(db):
    device = await make_device(db)
    chunks = load_log_chunks("afternoon")[:4]
    boot = chunks[0]["boot_epoch"]
    for raw in chunks[:3]:
        await store(db, device, {**raw, "boot_epoch": None})
    assert await snapshot(db) == {}
    await store(db, device, chunks[3])
    with_clock = await snapshot(db)
    await db.execute(delete(SensorMinute))
    await db.commit()
    await sensor_minutes.rebuild(db, None, DEFAULT_SETTINGS)
    await db.commit()
    assert await snapshot(db) == with_clock
    first = min(with_clock)
    assert first == datetime.fromtimestamp((boot + chunks[0]["start_ms"] // 1000) // 60 * 60, UTC)


async def test_rescore_changes_only_the_score(db):
    device = await make_device(db)
    await store_all(db, device, load_log_chunks("afternoon"))
    before = await snapshot(db)
    strict = DEFAULT_SETTINGS.__class__(**{**DEFAULT_SETTINGS.__dict__, "sats_full": 99, "sats_half": 98})
    count = await sensor_minutes.rescore(db, strict)
    await db.commit()
    after = await snapshot(db)
    assert count == len(before)
    assert {m: row[:4] + row[5:] for m, row in after.items()} == {
        m: row[:4] + row[5:] for m, row in before.items()
    }
    assert any(after[m][4] != before[m][4] for m in before)


async def test_cli_rebuilds_one_device(db):
    device = await make_device(db)
    await store_all(db, device, load_log_chunks("afternoon"))
    expected = await snapshot(db)
    await db.execute(delete(SensorMinute))
    await db.commit()
    assert await rebuild_sensor_minutes.run(db, "comm-1") == len(expected)
    assert await snapshot(db) == expected
    with pytest.raises(LookupError):
        await rebuild_sensor_minutes.run(db, "nope")
