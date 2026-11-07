"""The response schemas of devices: fields the API computes or adds (no database needed)."""

from datetime import UTC, datetime, timedelta

from app.iot import contract
from app.schemas.device import CommandRead, DeviceRead
from tests.factories import UNSET, info_payload, live_payload

SENT = datetime(2026, 10, 29, 12, 0, 0, tzinfo=UTC)


def command(**overrides: object) -> dict[str, object]:
    return {
        "id": "c1",
        "name": "ping",
        "args": {},
        "status": "sent",
        "error": None,
        "created_at": SENT,
        "acked_at": None,
        **overrides,
    }


def test_latency_none_without_ack():
    read = CommandRead.model_validate(command())
    assert read.latency_ms is None
    assert read.model_dump()["latency_ms"] is None


def test_latency_in_ms_after_ack():
    read = CommandRead.model_validate(command(status="acked", acked_at=SENT + timedelta(milliseconds=87.6)))
    assert read.latency_ms == 88
    assert read.model_dump(mode="json")["latency_ms"] == 88


def test_latency_with_naive_times_from_sqlite():
    naive = SENT.replace(tzinfo=None)
    read = CommandRead.model_validate(
        command(created_at=naive, acked_at=naive + timedelta(milliseconds=150), status="acked")
    )
    assert read.latency_ms == 150


def test_latency_is_in_the_openapi_schema():
    schema = CommandRead.model_json_schema(mode="serialization")
    assert "latency_ms" in schema["properties"]
    assert "latency_ms" in schema["required"]


def test_device_read_has_ip_and_reset_reason():
    device = DeviceRead.model_validate(
        {
            "device_id": "firebeetle",
            "name": "FireBeetle",
            "online": True,
            "last_seen_at": SENT,
            "firmware": "0.1.0",
            "board": "firebeetle2-esp32s3",
            "ip": "192.168.1.42",
            "reset_reason": "ota_rollback",
            "compass": {"mode": "quest", "target": None},
            "created_at": SENT,
        }
    )
    assert (device.ip, device.reset_reason) == ("192.168.1.42", "ota_rollback")


def test_payload_helpers_match_the_contract():
    info = contract.Info.model_validate_json(info_payload())
    assert info.reset_reason in contract.RESET_REASONS
    old = contract.Info.model_validate_json(info_payload(ip=UNSET, reset_reason=UNSET))
    assert old.ip is None and old.reset_reason is None
    live = contract.Live.model_validate_json(live_payload())
    assert set(live.data) == {"heap", "psram_free", "rssi", "chip_temp_c"}
