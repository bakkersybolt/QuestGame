"""The contract (contract/messages.json) and its two implementations must say the same.

- backend: app/iot/contract.py
- firmware: firmware/lib/contract/src/contract.h (parsed here; `pio test -e native` tests the C++ logic)

A failing test means one side changed without the other: use the skill `device-koppeling`.
Do not loosen these checks to close a sprint.
"""

import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.iot import contract
from app.models.guardian import GuardianElement

ROOT = Path(__file__).resolve().parents[2]
SPEC = json.loads((ROOT / "contract" / "messages.json").read_text(encoding="utf-8"))
FIRMWARE_HEADER = ROOT / "firmware" / "lib" / "contract" / "src" / "contract.h"


def firmware_constants() -> dict[str, object]:
    text = FIRMWARE_HEADER.read_text(encoding="utf-8")
    values: dict[str, object] = {}
    for name, value in re.findall(r"constexpr\s+(?:const\s+char\*|int)\s+(\w+)\s*=\s*([^;]+);", text):
        value = value.strip()
        values[name] = value.strip('"') if value.startswith('"') else int(value)
    names = re.search(r"LOG_LEVEL_NAMES\[\]\s*=\s*\{([^}]*)\}", text)
    values["LOG_LEVEL_NAMES"] = re.findall(r'"([^"]+)"', names.group(1)) if names else []
    return values


FW = firmware_constants()


def test_version_and_prefix():
    assert contract.VERSION == SPEC["version"] == FW["VERSION"]
    assert contract.TOPIC_PREFIX == SPEC["topic_prefix"] == FW["TOPIC_PREFIX"]


def test_topics():
    device_kinds = {k for k, t in SPEC["topics"].items() if t["direction"] == "device_to_backend"}
    assert set(contract.DEVICE_KINDS) == device_kinds
    for kind, qos in contract.DEVICE_KINDS.items():
        assert qos == SPEC["topics"][kind]["qos"], kind
    assert SPEC["topics"]["cmd"]["qos"] == contract.CMD_QOS
    firmware_kinds = {v for k, v in FW.items() if k.startswith("KIND_")}
    assert firmware_kinds == set(SPEC["topics"])


@pytest.mark.parametrize("kind", sorted(SPEC["messages"]))
def test_message_fields(kind):
    backend_to_device = {
        contract.KIND_CMD: contract.Command,
        contract.KIND_MODE: contract.Mode,
        contract.KIND_COMPASS: contract.Compass,
        contract.KIND_LOG_CHUNK_ACK: contract.LogChunkAck,
    }
    model = backend_to_device.get(kind) or contract.DEVICE_MESSAGES[kind]
    assert set(model.model_fields) == set(SPEC["messages"][kind]), f"velden van {kind}"


def test_states_levels_errors():
    assert set(contract.STATES) == set(SPEC["states"]) == {FW["STATE_ONLINE"], FW["STATE_OFFLINE"]}
    assert list(contract.LOG_LEVELS) == SPEC["log_levels"] == FW["LOG_LEVEL_NAMES"]
    assert set(contract.ERRORS) == set(SPEC["errors"]) == {v for k, v in FW.items() if k.startswith("ERROR_")}


def test_components():
    assert list(contract.COMPONENT_IDS) == SPEC["component_ids"]
    firmware_ids = [v for k, v in FW.items() if k.startswith("COMPONENT_")]
    assert firmware_ids == SPEC["component_ids"], "firmware COMPONENT_* (zelfde volgorde)"
    assert list(contract.COMPONENT_STATES) == list(SPEC["component_states"])
    assert [v for k, v in FW.items() if k.startswith("COMP_STATE_")] == list(SPEC["component_states"])
    assert max(len(state) for state in contract.COMPONENT_STATES) <= 16


def test_measurements():
    assert list(contract.MEASUREMENTS) == list(SPEC["measurements"])
    assert [v for k, v in FW.items() if k.startswith("MEASURE_")] == list(SPEC["measurements"])


def test_components_message():
    message = contract.Components.model_validate(
        {"v": 1, "components": {"imu": {"state": "ok"}, "camera": {"state": "error", "detail": "geen beeld"}}}
    )
    assert message.components["imu"].detail is None
    assert message.components["camera"].detail == "geen beeld"
    with pytest.raises(ValidationError):
        contract.Components.model_validate({"v": 1, "components": {"imu": {}}})


def test_reset_reasons():
    assert list(contract.RESET_REASONS) == SPEC["reset_reasons"]
    assert {v for k, v in FW.items() if k.startswith("RESET_")} == set(SPEC["reset_reasons"])
    assert max(len(reason) for reason in contract.RESET_REASONS) <= 16  # devices.reset_reason is String(16)


def test_info_optional_fields():
    old = contract.Info.model_validate({"v": 1, "firmware": "0.1.0", "board": "esp32dev"})
    assert old.ip is None and old.reset_reason is None
    new = contract.Info.model_validate(
        {
            "v": 1,
            "firmware": "0.1.0",
            "board": "firebeetle2-esp32s3",
            "ip": "192.168.1.42",
            "reset_reason": "panic",
        }
    )
    assert (new.ip, new.reset_reason) == ("192.168.1.42", "panic")


def test_live_is_not_telemetry():
    # Live data is never stored; the handler must not mistake it for telemetry
    live = contract.DEVICE_MESSAGES[contract.KIND_LIVE].model_validate(
        {"v": 1, "uptime_ms": 5, "data": {"heap": 1}}
    )
    assert not isinstance(live, contract.Telemetry)


@pytest.mark.parametrize(
    ("args", "valid"),
    [
        ({}, True),
        ({"seconds": 0}, True),
        ({"seconds": 300, "rate_hz": 1}, True),
        ({"rate_hz": 10}, True),
        ({"seconds": 301}, False),
        ({"seconds": -1}, False),
        ({"rate_hz": 0}, False),
        ({"rate_hz": 11}, False),
    ],
)
def test_live_args_limits(args, valid):
    if valid:
        parsed = contract.LiveArgs.model_validate(args)
        assert parsed.seconds == args.get("seconds", contract.LIVE_SECONDS_DEFAULT)
        assert parsed.rate_hz == args.get("rate_hz", contract.LIVE_RATE_HZ_DEFAULT)
    else:
        with pytest.raises(ValidationError):
            contract.LiveArgs.model_validate(args)


def test_commands_and_arguments():
    assert set(contract.COMMAND_ARGS) == set(SPEC["commands"])
    assert {v for k, v in FW.items() if k.startswith("CMD_")} == set(SPEC["commands"])
    for name, spec in SPEC["commands"].items():
        schema = contract.COMMAND_ARGS[name].model_json_schema()["properties"]
        for arg, rules in spec["args"].items():
            prefix = f"{name}_{arg}".upper()
            for key, schema_key, suffix in (
                ("min", "minimum", "MIN"),
                ("max", "maximum", "MAX"),
                ("default", "default", "DEFAULT"),
            ):
                if key in rules:
                    assert schema[arg][schema_key] == rules[key], f"backend {name}.{arg} {key}"
                    assert FW[f"{prefix}_{suffix}"] == rules[key], f"firmware {prefix}_{suffix}"


def test_diag_components():
    assert list(contract.DIAG_COMPONENTS) == list(SPEC["diag_components"])
    assert set(contract.DIAG_COMPONENTS) <= set(contract.COMPONENT_IDS)
    assert SPEC["commands"]["diag"]["args"]["component"]["enum"] == list(contract.DIAG_COMPONENTS)
    schema = contract.DiagArgs.model_json_schema()["properties"]["component"]
    assert schema["enum"] == list(contract.DIAG_COMPONENTS)
    assert [v for k, v in FW.items() if k.startswith("DIAG_COMPONENT_")] == list(contract.DIAG_COMPONENTS)


def test_diag_message():
    data = {"sats_used": 3, "utc": "12:00:01", "nmea": ["$GPGSV"]}
    message = contract.Diag.model_validate({"v": 1, "component": "gps", "uptime_ms": 5, "data": data})
    assert message.data["nmea"] == ["$GPGSV"]
    with pytest.raises(ValidationError):
        nested = {"pos": {"lat": 52.1}}
        contract.Diag.model_validate({"v": 1, "component": "gps", "uptime_ms": 5, "data": nested})


def test_log_component_is_optional():
    assert contract.Log.model_validate({"v": 1, "level": "info", "msg": "x"}).component is None
    log = contract.Log.model_validate({"v": 1, "level": "info", "msg": "x", "component": "gps"})
    assert log.component == "gps"


def test_mode_topic_and_values():
    spec = SPEC["topics"]["mode"]
    assert spec["direction"] == "backend_to_device"
    assert (spec["qos"], spec["retain"]) == (contract.MODE_QOS, contract.MODE_RETAIN) == (1, True)
    assert list(contract.MODES) == list(SPEC["modes"])
    assert [v for k, v in FW.items() if k.startswith("MODE_")] == list(SPEC["modes"]), "firmware MODE_*"
    assert contract.Mode.model_json_schema()["properties"]["mode"]["enum"] == list(contract.MODES)
    assert max(len(mode) for mode in contract.MODES) <= 16  # devices.mode is String(16)
    assert contract.Mode.model_validate({"v": 1, "mode": "low_energy"}).mode == "low_energy"
    with pytest.raises(ValidationError):
        contract.Mode.model_validate({"v": 1, "mode": "sleeping"})


def test_phrases_and_play_phrase():
    assert SPEC["phrases"] == contract.PHRASES
    firmware_phrases = [v for k, v in FW.items() if k.startswith("PHRASE_")]
    assert firmware_phrases == list(SPEC["phrases"]), "firmware PHRASE_*"
    assert SPEC["commands"]["play_phrase"]["args"]["phrase"]["enum"] == list(contract.PHRASES)
    schema = contract.PlayPhraseArgs.model_json_schema()["properties"]["phrase"]
    assert schema["enum"] == list(contract.PHRASES)
    with pytest.raises(ValidationError):
        contract.PlayPhraseArgs.model_validate({"phrase": "hello"})
    with pytest.raises(ValidationError):
        contract.PlayPhraseArgs.model_validate({})


def test_compass_topic_and_modes():
    spec = SPEC["topics"]["compass"]
    assert spec["direction"] == "backend_to_device"
    assert (spec["qos"], spec["retain"]) == (contract.COMPASS_QOS, contract.COMPASS_RETAIN) == (1, True)
    assert list(contract.COMPASS_MODES) == list(SPEC["compass_modes"])
    firmware_modes = [v for k, v in FW.items() if k.startswith("COMPASS_MODE_")]
    assert firmware_modes == list(SPEC["compass_modes"]), "firmware COMPASS_MODE_*"
    assert contract.Compass.model_json_schema()["properties"]["mode"]["enum"] == list(contract.COMPASS_MODES)
    limits = SPEC["compass_radius_m"]
    assert (limits["min"], limits["max"]) == (contract.COMPASS_RADIUS_M_MIN, contract.COMPASS_RADIUS_M_MAX)
    assert (FW["COMPASS_RADIUS_M_MIN"], FW["COMPASS_RADIUS_M_MAX"]) == (limits["min"], limits["max"])


@pytest.mark.parametrize(
    ("message", "valid"),
    [
        ({"v": 1, "mode": "off"}, True),
        ({"v": 1, "mode": "north"}, True),
        ({"v": 1, "mode": "target", "lat_e6": 52123456, "lon_e6": 5123456, "radius_m": 10}, True),
        ({"v": 1, "mode": "target", "lat_e6": -90000000, "lon_e6": 180000000, "radius_m": 30}, True),
        ({"v": 1, "mode": "target", "lat_e6": 52123456, "lon_e6": 5123456}, False),
        ({"v": 1, "mode": "target", "lat_e6": 52123456, "lon_e6": 5123456, "radius_m": 4}, False),
        ({"v": 1, "mode": "target", "lat_e6": 52123456, "lon_e6": 5123456, "radius_m": 31}, False),
        ({"v": 1, "mode": "target", "lat_e6": 90000001, "lon_e6": 5123456, "radius_m": 10}, False),
        ({"v": 1, "mode": "north", "lat_e6": 52123456, "lon_e6": 5123456, "radius_m": 10}, False),
        ({"v": 1, "mode": "quest"}, False),
        ({"v": 2, "mode": "off"}, False),
    ],
)
def test_compass_message(message, valid):
    if valid:
        assert contract.Compass.model_validate(message).model_dump(exclude_none=True) == message
    else:
        with pytest.raises(ValidationError):
            contract.Compass.model_validate(message)


def test_calibrate_compass_args():
    assert contract.CalibrateCompassArgs.model_validate({}).seconds == 20
    for seconds in (9, 61):
        with pytest.raises(ValidationError):
            contract.CalibrateCompassArgs.model_validate({"seconds": seconds})


def test_align_ring_args():
    spec = SPEC["commands"]["align_ring"]["args"]["step"]
    assert spec["enum"] == list(contract.ALIGN_RING_STEPS)
    assert contract.AlignRingArgs.model_json_schema()["properties"]["step"]["enum"] == list(
        contract.ALIGN_RING_STEPS
    )
    firmware_steps = [v for k, v in FW.items() if k.startswith("ALIGN_RING_STEP_")]
    assert firmware_steps == list(contract.ALIGN_RING_STEPS), "firmware ALIGN_RING_STEP_*"
    for step in contract.ALIGN_RING_STEPS:
        assert contract.AlignRingArgs.model_validate({"step": step}).step == step
    for args in ({}, {"step": "stop"}, {"step": 1}):
        with pytest.raises(ValidationError):
            contract.AlignRingArgs.model_validate(args)


# --- The continuous log (sprint 6) -----------------------------------------------------------------------

# The exact output of buildLogChunk in firmware/test/test_contract/ (test_build_log_chunk)
FIRMWARE_LOG_CHUNK = (
    '{"v":1,"session_id":"3f9a1c2e","seq":12,"boot_epoch":1762500000,"start_ms":720000,'
    '"activity":"sswwrr","steps":[0,0,1,1,3,3],"signals":[{"t":0,"gps_sats":7,"temp_c":12.3,'
    '"humidity":81.2,"wifi_rssi":-71,"battery_pct":88,"target_distance_m":42}]}'
)
FIRMWARE_LOG_CHUNK_WITHOUT_TIME = (
    '{"v":1,"session_id":"3f9a1c2e","seq":12,"boot_epoch":null,"start_ms":720000,'
    '"activity":"ss","steps":[0,0],"signals":[{"t":0,"wifi_rssi":null},{"t":1,"wifi_rssi":-20}]}'
)


def test_log_chunk_topics():
    for kind, direction in (
        (contract.KIND_LOG_CHUNK, "device_to_backend"),
        (contract.KIND_LOG_CHUNK_ACK, "backend_to_device"),
    ):
        spec = SPEC["topics"][kind]
        assert (spec["direction"], spec["qos"], spec["retain"]) == (direction, 1, False), kind
    assert contract.DEVICE_KINDS[contract.KIND_LOG_CHUNK] == 1
    assert (contract.LOG_CHUNK_ACK_QOS, contract.LOG_CHUNK_ACK_RETAIN) == (1, False)
    assert contract.DEVICE_MESSAGES[contract.KIND_LOG_CHUNK] is contract.LogChunk


def test_log_chunk_limits():
    spec = SPEC["log_chunk"]
    pairs = {
        "max_seconds": "LOG_CHUNK_MAX_SECONDS",
        "window": "LOG_CHUNK_WINDOW",
        "resend_after_s": "LOG_CHUNK_RESEND_AFTER_S",
        "signal_interval_s": "LOG_SIGNAL_INTERVAL_S",
        "max_signals": "LOG_CHUNK_MAX_SIGNALS",
        "seq_max": "LOG_SEQ_MAX",
    }
    for key, name in pairs.items():
        assert spec[key] == getattr(contract, name) == FW[name], name
    assert spec["max_seconds"] == 60 and spec["window"] == 4
    assert spec["max_signals"] == spec["max_seconds"] // spec["signal_interval_s"]
    assert spec["session_id_pattern"] == contract.LOG_SESSION_ID_PATTERN
    assert FW["LOG_SESSION_ID_LENGTH"] == 8
    boot = spec["boot_epoch"]
    assert (boot["min"], boot["max"]) == (contract.LOG_BOOT_EPOCH_MIN, contract.LOG_BOOT_EPOCH_MAX)
    assert (FW["LOG_BOOT_EPOCH_MIN"], FW["LOG_BOOT_EPOCH_MAX"]) == (boot["min"], boot["max"])
    assert spec["start_ms_max"] == contract.LOG_START_MS_MAX == 2**32 - 1


def test_activity_codes():
    assert list(contract.ACTIVITY_CODES) == list(SPEC["activity_codes"])
    assert FW["ACTIVITY_CODES"] == "".join(SPEC["activity_codes"])


def test_log_keys():
    assert list(contract.LOG_KEYS) == list(SPEC["log_keys"])
    signal_schema = contract.LogSignal.model_json_schema()["properties"]
    for key, rules in SPEC["log_keys"].items():
        name = f"LOG_{key.upper()}"
        limits = (rules["min"], rules["max"])
        assert (getattr(contract, f"{name}_MIN"), getattr(contract, f"{name}_MAX")) == limits
        assert (FW[f"{name}_MIN"], FW[f"{name}_MAX"]) == (rules["min"], rules["max"]), f"firmware {name}"
        if key == "steps":
            continue
        options = signal_schema[key]["anyOf"][0]
        assert (options["minimum"], options["maximum"]) == (rules["min"], rules["max"]), key
    assert set(signal_schema) == {"t", *contract.LOG_KEYS} - {"steps"}


def test_firmware_log_chunks_are_valid():
    chunk = contract.LogChunk.model_validate_json(FIRMWARE_LOG_CHUNK)
    assert (chunk.session_id, chunk.seq, chunk.seconds) == ("3f9a1c2e", 12, 6)
    assert chunk.signals[0].home_wifi_visible is True
    without_time = contract.LogChunk.model_validate_json(FIRMWARE_LOG_CHUNK_WITHOUT_TIME)
    assert without_time.boot_epoch is None
    assert [s.home_wifi_visible for s in without_time.signals] == [False, True]
    assert contract.LogSignal.model_validate({"t": 3}).home_wifi_visible is None


def _chunk(**overrides):
    return {**json.loads(FIRMWARE_LOG_CHUNK), **overrides}


@pytest.mark.parametrize(
    "overrides",
    [
        {"session_id": "3F9A1C2E"},
        {"session_id": "3f9a1c2"},
        {"seq": -1},
        {"boot_epoch": 1000},
        {"start_ms": -1},
        {"activity": "sswwrx", "steps": [0] * 6},
        {"activity": "s" * 61, "steps": [0] * 61},
        {"activity": "", "steps": []},
        {"steps": [0, 0, 1]},
        {"steps": [0, 0, 1, 1, 3, 16]},
        {"signals": [{"t": 6}]},
        {"signals": [{"t": 2}, {"t": 2}]},
        {"signals": [{"t": i} for i in range(7)], "activity": "s" * 60, "steps": [0] * 60},
        {"signals": [{"t": 0, "temp_c": 85.1}]},
        {"signals": [{"t": 0, "wifi_rssi": 0}]},
        {"signals": [{"t": 0, "gps_sats": 51}]},
        {"v": 2},
    ],
)
def test_invalid_log_chunks_are_refused(overrides):
    with pytest.raises(ValidationError):
        contract.LogChunk.model_validate(_chunk(**overrides))


def test_boot_epoch_is_required_but_nullable():
    fields = _chunk()
    del fields["boot_epoch"]
    with pytest.raises(ValidationError):
        contract.LogChunk.model_validate(fields)


def test_log_chunk_ack():
    ack = contract.LogChunkAck(v=contract.VERSION, session_id="3f9a1c2e", seq=12)
    assert json.loads(ack.model_dump_json()) == {"v": 1, "session_id": "3f9a1c2e", "seq": 12}
    with pytest.raises(ValidationError):
        contract.LogChunkAck.model_validate({"v": 1, "session_id": "x", "seq": 1})


def test_signal_command():
    args = SPEC["commands"]["signal"]["args"]
    assert args["pattern"]["enum"] == list(contract.SIGNAL_PATTERNS) == [FW["SIGNAL_PATTERN_CONTACT"]]
    assert args["color"]["enum"] == list(contract.SIGNAL_COLORS)
    assert [v for k, v in FW.items() if k.startswith("SIGNAL_COLOR_")] == list(contract.SIGNAL_COLORS)
    schema = contract.SignalArgs.model_json_schema()["properties"]
    assert schema["color"]["enum"] == list(contract.SIGNAL_COLORS)
    # The colours are the guardian elements
    assert list(contract.SIGNAL_COLORS) == [element.value for element in GuardianElement]
    assert contract.SignalArgs.model_validate({"pattern": "contact", "color": "wind"}).color == "wind"
    for bad in ({"pattern": "contact", "color": "lavender"}, {"pattern": "blink", "color": "wind"}, {}):
        with pytest.raises(ValidationError):
            contract.SignalArgs.model_validate(bad)


def test_storage_full_error():
    assert contract.ERROR_STORAGE_FULL == "storage_full" == FW["ERROR_STORAGE_FULL"]
    assert "storage_full" in SPEC["errors"]
