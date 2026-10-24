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

from app.iot import contract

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
    model = contract.Command if kind == "cmd" else contract.DEVICE_MESSAGES[kind]
    assert set(model.model_fields) == set(SPEC["messages"][kind]), f"velden van {kind}"


def test_states_levels_errors():
    assert set(contract.STATES) == set(SPEC["states"]) == {FW["STATE_ONLINE"], FW["STATE_OFFLINE"]}
    assert list(contract.LOG_LEVELS) == SPEC["log_levels"] == FW["LOG_LEVEL_NAMES"]
    assert set(contract.ERRORS) == set(SPEC["errors"]) == {v for k, v in FW.items() if k.startswith("ERROR_")}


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
