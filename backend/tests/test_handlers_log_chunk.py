"""A `log_chunk` through `handle_device_message` (app/iot/handlers.py), as the broker delivers it."""

import json

import pytest
from sqlalchemy import func, select

from app.iot import contract
from app.iot.handlers import handle_device_message
from app.models.log import LogChunk
from tests.factories import UNSET, load_log_chunks, log_chunk_payload, make_device
from tests.test_log_sync import open_meteo  # noqa: F401 - autouse fixture: Open-Meteo never goes online

TOPIC = contract.topic("comm-1", contract.KIND_LOG_CHUNK)


def ack_topics(iot) -> list[str]:
    return [topic for topic, *_ in iot.broker.published]


async def chunk_count(db) -> int:
    return await db.scalar(select(func.count(LogChunk.id)))


async def test_valid_chunk_is_stored_and_acknowledged(db, iot):
    await make_device(db)
    await handle_device_message(db, iot.hub, TOPIC, log_chunk_payload(), iot=iot)
    assert await chunk_count(db) == 1
    assert iot.broker.published == [
        (
            contract.topic("comm-1", contract.KIND_LOG_CHUNK_ACK),
            {"v": contract.VERSION, "session_id": "3f9a1c2e", "seq": 0},
            contract.LOG_CHUNK_ACK_QOS,
            contract.LOG_CHUNK_ACK_RETAIN,
        )
    ]


async def test_raw_payload_is_stored(db, iot):
    await make_device(db)
    raw = load_log_chunks("afternoon")[0]
    await handle_device_message(db, iot.hub, TOPIC, json.dumps(raw).encode(), iot=iot)
    assert (await db.scalar(select(LogChunk))).payload == raw


@pytest.mark.parametrize(
    "overrides",
    [
        {"session_id": "XYZ"},
        {"activity": "sx"},
        {"steps": [0]},
        {"boot_epoch": UNSET},
        {"v": 99},
        {"signals": [{"t": 70}]},
    ],
)
async def test_invalid_chunk_gets_no_ack(db, iot, caplog, overrides):
    await make_device(db)
    await handle_device_message(db, iot.hub, TOPIC, log_chunk_payload(**overrides), iot=iot)
    assert await chunk_count(db) == 0
    assert iot.broker.published == []
    assert "Ongeldig log_chunk-bericht" in caplog.text


async def test_unknown_device_gets_no_ack(db, iot):
    await handle_device_message(db, iot.hub, TOPIC, log_chunk_payload(), iot=iot)
    assert await chunk_count(db) == 0
    assert iot.broker.published == []


async def test_without_iot_the_chunk_is_ignored(db, iot, caplog):
    """Without a broker to acknowledge it the device sends the chunk again: nothing is stored now."""
    await make_device(db)
    await handle_device_message(db, iot.hub, TOPIC, log_chunk_payload())
    assert await chunk_count(db) == 0
    assert "geen broker" in caplog.text


async def test_duplicate_is_acknowledged_again(db, iot):
    await make_device(db)
    for _ in range(3):
        await handle_device_message(db, iot.hub, TOPIC, log_chunk_payload(), iot=iot)
    assert await chunk_count(db) == 1
    assert len(ack_topics(iot)) == 3


async def test_log_chunk_event_on_the_hub(db, iot):
    await make_device(db)
    async with iot.hub.subscribe() as queue:
        await handle_device_message(db, iot.hub, TOPIC, log_chunk_payload(seq=4), iot=iot)
        event = queue.get_nowait()
    assert event["type"] == contract.KIND_LOG_CHUNK
    assert (event["device_id"], event["session_id"], event["seq"], event["seconds"], event["duplicate"]) == (
        "comm-1",
        "3f9a1c2e",
        4,
        60,
        False,
    )
