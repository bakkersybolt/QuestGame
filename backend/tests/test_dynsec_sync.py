"""At startup the role of every existing device gets the ACLs of the current contract (e.g. `live`)."""

from typing import Any

from app.core.config import settings
from app.iot import contract, dynsec
from app.iot.broker import Broker, BrokerUnavailable, DynsecError
from app.iot.service import sync_device_roles
from app.models.device import Device


def _published_topics(commands: dynsec.Commands) -> set[str]:
    return {c["topic"] for c in commands if c["acltype"] == "publishClientSend"}


async def _add_devices(db, *device_ids: str) -> None:
    db.add_all(Device(device_id=device_id, name=device_id) for device_id in device_ids)
    await db.commit()


def test_device_acls_cover_every_kind_of_the_contract():
    commands = dynsec.device_acls("kas")
    assert all(c["command"] == "addRoleACL" and c["rolename"] == "device-kas" for c in commands)
    assert _published_topics(commands) == {f"devices/kas/{kind}" for kind in contract.DEVICE_KINDS}
    assert {"devices/kas/live", "devices/kas/log_chunk"} <= _published_topics(commands)
    subscribe = [c for c in commands if c["acltype"] == "subscribeLiteral"]
    assert [c["topic"] for c in subscribe] == [
        "devices/kas/cmd",
        "devices/kas/mode",
        "devices/kas/compass",
        "devices/kas/log_chunk_ack",
    ]


def test_create_device_uses_the_same_acls():
    created = dynsec.create_device("kas", "geheim")
    assert [c for c in created if c["command"] == "addRoleACL"] == dynsec.device_acls("kas")


def test_backend_role_may_send_commands_publish_mode_and_compass_and_ack_log_chunks():
    commands = dynsec.backend_role()
    assert _published_topics(commands[1:]) == {
        "devices/+/cmd",
        "devices/+/mode",
        "devices/+/compass",
        "devices/+/log_chunk_ack",
    }


async def test_sync_tops_up_every_existing_device(db, iot):
    await _add_devices(db, "kas", "schuur")
    broker = iot.broker

    assert await sync_device_roles(db, broker) == 2
    assert broker.dynsec_calls == [dynsec.device_acls("kas"), dynsec.device_acls("schuur")]


async def test_sync_is_safe_to_repeat_and_ignores_already_exists(db, iot):
    """The broker answers "ACL with this topic already exists" for an ACL the role already has."""
    await _add_devices(db, "kas")

    class AlreadyThere(type(iot.broker)):
        async def dynsec(self, commands: list[dict[str, Any]], ignore_errors: bool = False):
            assert ignore_errors, "bestaat al is geen fout"
            return await super().dynsec(commands, ignore_errors)

    broker = AlreadyThere()
    assert await sync_device_roles(db, broker) == 1
    assert await sync_device_roles(db, broker) == 1
    assert len(broker.dynsec_calls) == 2


async def test_sync_without_devices_sends_nothing(db, iot):
    broker = iot.broker
    assert await sync_device_roles(db, broker) == 0
    assert broker.dynsec_calls == []


async def test_sync_without_broker_stops_quietly(db, iot):
    await _add_devices(db, "kas", "schuur")
    broker = iot.broker
    broker.connected = False
    assert await sync_device_roles(db, broker) == 0


async def test_sync_skips_a_refused_role_and_continues(db, iot):
    await _add_devices(db, "kas", "schuur")

    class RefusesKas(type(iot.broker)):
        async def dynsec(self, commands: list[dict[str, Any]], ignore_errors: bool = False):
            if commands[0]["rolename"] == "device-kas":
                raise DynsecError("addRoleACL: Internal error")
            return await super().dynsec(commands, ignore_errors)

    broker = RefusesKas()
    assert await sync_device_roles(db, broker) == 1
    assert broker.dynsec_calls == [dynsec.device_acls("schuur")]


class FakeClient:
    """Just enough of aiomqtt.Client for Broker._serve: records subscriptions, has no messages."""

    def __init__(self) -> None:
        self.subscriptions: list[tuple[str, int]] = []

    async def subscribe(self, topic: str, qos: int = 0) -> None:
        self.subscriptions.append((topic, qos))

    @property
    def messages(self):
        async def empty():
            return
            yield

        return empty()


async def test_broker_subscribes_to_live_and_runs_the_hook_after_connecting(monkeypatch):
    calls: list[str] = []

    async def ignore(topic: str, payload: bytes) -> None:
        pass

    async def on_connected() -> None:
        calls.append("connected")

    async def role_already_there() -> bool:
        return False

    broker = Broker(settings, ignore, on_connected)
    monkeypatch.setattr(broker, "_ensure_backend_role", role_already_there)
    client = FakeClient()
    await broker._serve(client)

    assert ("devices/+/live", 0) in client.subscriptions
    assert {topic for topic, _ in client.subscriptions} >= {
        contract.topic("+", kind) for kind in contract.DEVICE_KINDS
    }
    assert calls == ["connected"]


async def test_a_failing_hook_does_not_drop_the_connection(monkeypatch):
    async def ignore(topic: str, payload: bytes) -> None:
        pass

    async def on_connected() -> None:
        raise BrokerUnavailable("geen antwoord van de dynamic security van de broker")

    async def role_already_there() -> bool:
        return False

    broker = Broker(settings, ignore, on_connected)
    monkeypatch.setattr(broker, "_ensure_backend_role", role_already_there)
    await broker._serve(FakeClient())  # no exception: the reader just ends (no messages)
