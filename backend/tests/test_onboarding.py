"""Linking a communicator at the first player login and starting the onboarding over (sprint 5, plak 23).

Besluiten "Koppelen", "Reset onboarding" and "Wie spreekt wanneer" in the sprint 5 build plan.
"""

from datetime import UTC, date, datetime

import pytest
from sqlalchemy import func, select

from app.models.device import Device
from app.models.guardian import Guardian
from app.models.message import Message
from app.models.meter import Meter
from app.models.player import Player
from app.models.quest import Quest
from app.services import onboarding
from app.services.onboarding import LOCAL_ZONE, link_device, season_element
from tests.factories import make_device, make_linked_player, make_player

LOGIN = "/api/v1/auth/player-login"
RESET = "/api/v1/player/reset-onboarding"
CODE = {"device_id": "comm-1", "code": "3751"}


async def _count(db, model) -> int:
    return await db.scalar(select(func.count()).select_from(model))


async def _counts(db) -> dict[str, int]:
    return {m.__tablename__: await _count(db, m) for m in (Guardian, Meter, Message, Quest)}


async def _fresh(db, model, pk):
    db.expire_all()
    return await db.get(model, pk)


@pytest.mark.parametrize(
    ("day", "element"),
    [
        (date(2026, 3, 1), "water"),
        (date(2026, 5, 31), "water"),
        (date(2026, 6, 1), "fire"),
        (date(2026, 8, 31), "fire"),
        (date(2026, 9, 1), "wind"),
        (date(2026, 11, 30), "wind"),
        (date(2026, 12, 1), "ice"),
        (date(2027, 1, 15), "ice"),
        (date(2027, 2, 28), "ice"),
    ],
)
def test_season_element(day, element):
    assert season_element(day) == element


async def test_first_login_links_everything_once(anon_client, db, iot):
    player = await make_player(db)
    await make_device(db, "comm-1", login_code="3751")
    assert (await anon_client.post(LOGIN, json=CODE)).status_code == 204

    player = await _fresh(db, Player, player.id)
    assert player.onboarded_at is not None
    assert player.buddy_element == season_element(datetime.now(LOCAL_ZONE).date())
    assert player.comm_energy == 5
    device = await db.scalar(select(Device).where(Device.device_id == "comm-1"))
    assert (device.player_id, device.mode) == (player.id, "low_energy")
    assert await _counts(db) == {"guardians": 4, "meters": 9, "messages": 1, "quests": 1}

    guardians = (await db.scalars(select(Guardian))).all()
    assert {g.element for g in guardians} == {"fire", "wind", "ice", "water"}
    assert all(g.status == "offline" and g.revealed_at is None for g in guardians)
    meters = {m.key: m.state for m in (await db.scalars(select(Meter))).all()}
    working = {key for key, state in meters.items() if state == "working"}
    assert working == {"battery", "movement", "connection"}
    assert set(meters.values()) == {"working", "needs_repair"}

    quest = await db.scalar(select(Quest))
    assert (quest.source, quest.quest_type, quest.params, quest.energy_reward, quest.status) == (
        "onboarding",
        "run_intervals",
        {"runs": 3, "seconds": 20},
        30,
        "open",
    )
    assert quest.instruction == "Ren 3 keer kort, telkens 20 tellen. Neem alleen je communicator mee."
    message = await db.scalar(select(Message))
    assert (message.template_key, message.guardian_element, message.clarity, message.read_at) == (
        "onboarding_energy_low",
        None,
        100,
        None,
    )
    assert message.text == "Communicatie-energie laag! Laad op door buiten te rennen."

    # The mode is published retained; the communicator speaks itself, so no play_phrase
    assert iot.broker.modes() == [("comm-1", "low_energy")]
    assert iot.broker.commands == []


async def test_first_login_creates_the_player_if_missing(anon_client, db):
    await make_device(db, "comm-1", login_code="3751")
    assert (await anon_client.post(LOGIN, json=CODE)).status_code == 204
    assert await _count(db, Player) == 1


async def test_second_login_does_not_link_again(anon_client, db, iot):
    await make_device(db, "comm-1", login_code="3751")
    assert (await anon_client.post(LOGIN, json=CODE)).status_code == 204
    player = await db.scalar(select(Player))
    onboarded_at = player.onboarded_at
    assert (await anon_client.post(LOGIN, json=CODE)).status_code == 204

    assert await _counts(db) == {"guardians": 4, "meters": 9, "messages": 1, "quests": 1}
    assert (await _fresh(db, Player, player.id)).onboarded_at == onboarded_at
    assert iot.broker.modes() == [("comm-1", "low_energy")]


async def test_login_on_a_linked_device_keeps_the_state(anon_client, db, iot):
    player, _ = await make_linked_player(db)
    player.comm_energy = 40
    await db.commit()
    assert (await anon_client.post(LOGIN, json=CODE)).status_code == 204
    assert (await _fresh(db, Player, player.id)).comm_energy == 40
    assert iot.broker.modes() == []


async def test_second_communicator_of_an_onboarded_player_keeps_everything(db):
    player, _ = await make_linked_player(db)
    other = await make_device(db, "comm-2", login_code="4862")
    await link_device(db, other, player)
    assert await _counts(db) == {"guardians": 4, "meters": 9, "messages": 1, "quests": 1}
    assert (other.player_id, other.mode) == (player.id, "low_energy")


async def test_link_device_buddy_follows_the_local_date(db):
    player = await make_player(db)
    device = await make_device(db, "comm-1", login_code="3751")
    # 30 November 23:30 UTC is already 1 December in the Netherlands: winter, ice
    await link_device(db, device, player, now=datetime(2026, 11, 30, 23, 30, tzinfo=UTC))
    assert (await _fresh(db, Player, player.id)).buddy_element == "ice"


async def test_link_device_without_broker_still_links(anon_client, db, iot):
    iot.broker.connected = False
    await make_device(db, "comm-1", login_code="3751")
    assert (await anon_client.post(LOGIN, json=CODE)).status_code == 204
    device = await db.scalar(select(Device))
    assert device.mode == "low_energy"


async def test_reset_onboarding(client, db, iot):
    player, device = await make_linked_player(db)
    player.comm_energy = 60
    await db.commit()
    player_pk, device_pk = player.id, device.id
    assert (await client.post(RESET)).status_code == 204

    player = await _fresh(db, Player, player_pk)
    assert (player.onboarded_at, player.buddy_element, player.comm_energy) == (None, None, 5)
    assert await _counts(db) == {"guardians": 0, "meters": 0, "messages": 0, "quests": 0}
    device = await _fresh(db, Device, device_pk)
    assert (device.player_id, device.mode, device.login_code) == (None, "unlinked", "3751")
    assert iot.broker.modes() == [("comm-1", "unlinked")]


async def test_reset_by_the_player_works_too(player_client, db, iot):
    player = await db.get(Player, player_client.player_id)
    await make_linked_player(db, player=player)
    assert (await player_client.post(RESET)).status_code == 204
    assert iot.broker.modes() == [("comm-1", "unlinked")]


async def test_reset_without_link_is_harmless(client, db, iot):
    assert (await client.post(RESET)).status_code == 204
    assert iot.broker.modes() == []


async def test_after_a_reset_the_same_flow_works_again(client, anon_client, db, iot):
    await make_device(db, "comm-1", login_code="3751")
    assert (await anon_client.post(LOGIN, json=CODE)).status_code == 204
    assert (await client.post(RESET)).status_code == 204
    assert (await anon_client.post(LOGIN, json=CODE)).status_code == 204
    assert await _counts(db) == {"guardians": 4, "meters": 9, "messages": 1, "quests": 1}
    assert iot.broker.modes() == [("comm-1", "low_energy"), ("comm-1", "unlinked"), ("comm-1", "low_energy")]


async def test_console_is_notified(anon_client, client, db, monkeypatch):
    notified: list[int] = []

    async def record(player_id: int) -> None:
        notified.append(player_id)

    for module in (
        "app.api.v1.endpoints.auth",
        "app.api.v1.endpoints.player",
        "app.api.v1.endpoints.devices",
    ):
        monkeypatch.setattr(f"{module}.notify_console", record)
    await make_device(db, "comm-1", login_code="3751")
    await anon_client.post(LOGIN, json=CODE)
    player_id = (await db.scalar(select(Player))).id
    await client.post(RESET)
    await anon_client.post(LOGIN, json=CODE)
    await client.post("/api/v1/devices/comm-1/unlink")
    assert notified == [player_id] * 4


async def test_unlink_of_a_device_that_is_not_linked_notifies_nobody(client, db, monkeypatch):
    notified: list[int] = []

    async def record(player_id: int) -> None:
        notified.append(player_id)

    monkeypatch.setattr("app.api.v1.endpoints.devices.notify_console", record)
    await make_device(db, "comm-1")
    assert (await client.post("/api/v1/devices/comm-1/unlink")).status_code == 204
    assert notified == []


def test_mode_for_energy():
    assert onboarding.mode_for_energy(5) == "low_energy"
    assert onboarding.mode_for_energy(49) == "low_energy"
    assert onboarding.mode_for_energy(50) == "connected"
