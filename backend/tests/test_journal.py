"""Message journal (Debug tab): raw messages in both directions, also the ones the contract rejects."""

import json
from typing import Any

from app.iot import contract
from app.iot.broker import Broker
from app.iot.journal import OTHER_DEVICE, MessageJournal
from app.iot.service import record_message
from tests.factories import live_payload

API = "/api/v1/devices"
LOG_TOPIC = contract.topic("kas", contract.KIND_LOG)


def _log(msg: str = "hallo") -> bytes:
    return json.dumps({"v": contract.VERSION, "level": "info", "msg": msg}).encode()


def test_valid_message_is_kept_raw_and_parsed():
    journal = MessageJournal()
    entry = journal.record("in", LOG_TOPIC, _log())

    assert entry.device_id == "kas" and entry.kind == "log" and entry.direction == "in"
    assert entry.valid and entry.error is None
    assert entry.parsed == {"v": 1, "level": "info", "msg": "hallo"}
    assert entry.raw == _log().decode() and entry.size == len(_log())


def test_rejected_messages_are_kept_with_the_reason():
    journal = MessageJournal()
    bad_level = journal.record("in", LOG_TOPIC, json.dumps({"v": 1, "level": "loud", "msg": "x"}).encode())
    not_json = journal.record("in", LOG_TOPIC, b"{kapot")
    old_version = journal.record("in", LOG_TOPIC, json.dumps({"v": 99, "level": "info", "msg": "x"}).encode())
    unknown_kind = journal.record("in", contract.topic("kas", "gps_raw"), b"{}")

    assert not bad_level.valid and bad_level.error.startswith("level:")
    assert bad_level.parsed["level"] == "loud", "de JSON blijft zichtbaar, ook als hij is afgekeurd"
    assert not not_json.valid and not_json.parsed is None and not_json.raw == "{kapot"
    assert not old_version.valid and old_version.error.startswith("v:")
    assert not unknown_kind.valid and "gps_raw" in unknown_kind.error
    assert len(journal.entries("kas")) == 4


def test_topic_outside_the_contract_goes_to_a_separate_bucket():
    journal = MessageJournal()
    entry = journal.record("in", "iets/anders", b"{}")
    assert entry.device_id == OTHER_DEVICE and not entry.valid
    assert journal.entries("kas") == []


def test_outgoing_command_is_checked_as_a_command():
    journal = MessageJournal()
    command = contract.Command(v=1, id="c1", name="ping", args={})
    entry = journal.record(
        "out", contract.topic("kas", contract.KIND_CMD), command.model_dump_json().encode()
    )
    assert entry.direction == "out" and entry.kind == "cmd" and entry.valid


def test_only_the_last_entries_per_device_are_kept_newest_first():
    journal = MessageJournal(max_entries=3)
    for i in range(5):
        journal.record("in", LOG_TOPIC, _log(f"bericht {i}"))

    assert [entry.parsed["msg"] for entry in journal.entries("kas")] == [
        "bericht 4",
        "bericht 3",
        "bericht 2",
    ]
    assert [entry.parsed["msg"] for entry in journal.entries("kas", limit=1)] == ["bericht 4"]


def test_filter_on_kind_and_direction():
    journal = MessageJournal()
    journal.record("in", LOG_TOPIC, _log())
    journal.record("in", contract.topic("kas", contract.KIND_LIVE), live_payload())
    journal.record("out", contract.topic("kas", contract.KIND_CMD), b"{}")

    assert [entry.kind for entry in journal.entries("kas", kind="live")] == ["live"]
    assert [entry.kind for entry in journal.entries("kas", direction="out")] == ["cmd"]


def test_the_least_active_device_is_dropped_beyond_the_maximum():
    journal = MessageJournal(max_devices=2)
    journal.record("in", contract.topic("a", "log"), _log())
    journal.record("in", contract.topic("b", "log"), _log())
    journal.record("in", contract.topic("a", "log"), _log())  # a is active again
    journal.record("in", contract.topic("c", "log"), _log())

    assert journal.entries("b") == []
    assert len(journal.entries("a")) == 2 and len(journal.entries("c")) == 1


async def test_recorded_message_reaches_the_hub_as_raw_event(iot):
    async with iot.hub.subscribe() as events:
        await record_message(iot.journal, iot.hub, "in", LOG_TOPIC, _log())
        event = events.get_nowait()

    assert event["type"] == "raw" and event["device_id"] == "kas"
    assert event["direction"] == "in" and event["kind"] == "log" and event["valid"] is True
    assert event["at"].endswith("Z"), "de tijd van ontvangst in UTC"


class _FakeClient:
    def __init__(self) -> None:
        self.published: list[tuple[str, Any]] = []

    async def publish(self, topic: str, message: str, qos: int = 0, retain: bool = False) -> None:
        self.published.append((topic, message))


async def test_broker_reports_device_publishes_only():
    sent: list[tuple[str, bytes]] = []

    async def on_sent(topic: str, payload: bytes) -> None:
        sent.append((topic, payload))

    async def on_message(topic: str, payload: bytes) -> None:
        pass

    broker = Broker(settings=None, on_message=on_message, on_sent=on_sent)  # type: ignore[arg-type]
    broker._client = _FakeClient()  # type: ignore[assignment]
    broker._connected.set()

    command = contract.Command(v=1, id="c1", name="ping", args={})
    await broker.send_command("kas", command)
    await broker.publish("$CONTROL/dynamic-security/v1", {"commands": []})

    assert [topic for topic, _ in sent] == ["devices/kas/cmd"], "dynsec-verkeer hoort niet in het logboek"
    assert json.loads(sent[0][1])["id"] == "c1"


async def test_messages_endpoint(client, iot):
    assert (await client.post(API, json={"name": "Kas"})).status_code == 201
    iot.journal.record("in", LOG_TOPIC, _log())
    iot.journal.record("out", contract.topic("kas", contract.KIND_CMD), b"{}")

    response = await client.get(f"{API}/kas/messages")
    assert response.status_code == 200
    body = response.json()
    assert [entry["direction"] for entry in body] == ["out", "in"]
    assert body[0]["valid"] is False and body[1]["parsed"]["msg"] == "hallo"

    only_in = (await client.get(f"{API}/kas/messages", params={"direction": "in"})).json()
    assert [entry["kind"] for entry in only_in] == ["log"]
    assert (await client.get(f"{API}/onbekend/messages")).status_code == 404


async def test_deleting_a_device_clears_its_journal(client, iot):
    assert (await client.post(API, json={"name": "Kas"})).status_code == 201
    iot.journal.record("in", LOG_TOPIC, _log())
    assert (await client.delete(f"{API}/kas")).status_code == 204
    assert iot.journal.entries("kas") == []
