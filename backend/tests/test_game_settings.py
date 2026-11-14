"""The game settings service (track C, sprint 6b): versions, restore, preview stores nothing, `recalculate:
all` recalculates the outings but never the energy, and skips outings that are still receiving."""

from datetime import UTC
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import func, select

from app.models.game_event import GameEvent
from app.models.game_settings import GameSettings
from app.models.outing import OutingResult
from app.models.player import Player
from app.schemas.game_settings import Recalculate
from app.services import game_settings, sensor_minutes
from app.services.game_settings_defs import active_settings
from tests.factories import make_afternoon_with_outing, make_game_settings

BASE = "/api/v1/settings/game"


@pytest.fixture
def rescore(monkeypatch) -> AsyncMock:
    # sensor_minutes.rescore is built by track A; mocked until the merge
    mock = AsyncMock(return_value=0)
    monkeypatch.setattr(sensor_minutes, "rescore", mock)
    return mock


async def _snapshot(db) -> tuple:
    db.expire_all()
    results = [
        (r.outing_id, r.outdoor_seconds, r.fraction, r.passed, r.energy_gained, r.settings_version)
        for r in await db.scalars(select(OutingResult).order_by(OutingResult.id))
    ]
    energy = [p.comm_energy for p in await db.scalars(select(Player).order_by(Player.id))]
    versions = await db.scalar(select(func.count()).select_from(GameSettings))
    events = await db.scalar(select(func.count()).select_from(GameEvent))
    return results, energy, versions, events


async def test_exactly_one_active_version(db, iot, rescore):
    await game_settings.save(db, iot, {"sats_full": 8}, "eerste", Recalculate.NONE)
    await game_settings.save(db, iot, {"sats_full": 9}, None, Recalculate.NONE)
    active = (await db.scalars(select(GameSettings).where(GameSettings.is_active.is_(True)))).all()
    assert [row.version for row in active] == [2]
    assert (await active_settings(db))[1].sats_full == 9
    rescore.assert_not_called()


async def test_versions_newest_first_with_changes(db):
    await make_game_settings(db, {"sats_full": 8}, 1)
    await make_game_settings(db, {"sats_full": 8, "sats_half": 4}, 2)
    versions = await game_settings.list_versions(db)
    assert [v.version for v in versions] == [2, 1]
    assert [(c.key, c.before, c.after) for c in versions[0].changes] == [("sats_half", 3, 4)]
    assert [(c.key, c.before, c.after) for c in versions[1].changes] == [("sats_full", 6, 8)]
    assert [v.is_active for v in versions] == [True, False]


async def test_restore_makes_a_new_version_with_the_old_values(db, iot, rescore):
    await make_game_settings(db, {"wifi_weak_dbm": -70}, 1)
    await make_game_settings(db, {"wifi_weak_dbm": -90}, 2)
    saved = await game_settings.restore(db, 1)
    assert saved.version == 3
    version, values = await active_settings(db)
    assert (version, values.wifi_weak_dbm) == (3, -70)
    with pytest.raises(game_settings.VersionNotFound):
        await game_settings.restore(db, 42)


async def test_preview_leaves_the_database_unchanged(db, iot):
    afternoon = await make_afternoon_with_outing(db, with_receiving=True)
    outing_id = afternoon.outing.id
    before = await _snapshot(db)
    result = await game_settings.preview(db, {"outdoor_threshold": 1, "run_tolerance_s": 0}, None, None)
    assert await _snapshot(db) == before
    assert result.skipped_receiving == 1
    assert [p.outing_id for p in result.outings] == [outing_id]


async def test_preview_rolls_back_when_it_fails_halfway(db, monkeypatch):
    await make_afternoon_with_outing(db)
    before = await _snapshot(db)

    async def broken(*_args, **_kwargs):
        db.add(GameSettings(version=99, values={}, is_active=False))
        await db.flush()
        raise RuntimeError("halfway")

    monkeypatch.setattr(game_settings, "measure_outing", broken)
    with pytest.raises(RuntimeError):
        await game_settings.preview(db, {}, None, None)
    assert await _snapshot(db) == before


async def test_preview_filter_from_to(db):
    afternoon = await make_afternoon_with_outing(db)
    after = afternoon.outing.started_at.replace(hour=23, tzinfo=UTC)
    assert (await game_settings.preview(db, {}, after, None)).outings == []
    assert len((await game_settings.preview(db, {}, None, after)).outings) == 1


async def test_preview_strict_threshold_changes_passed(db):
    await make_afternoon_with_outing(db)
    result = await game_settings.preview(db, {"run_tolerance_s": 0, "max_gap_seconds": 0}, None, None)
    (outing,) = result.outings
    assert outing.passed_changed == (outing.old.passed != outing.new.passed)


async def test_recalculate_all_never_changes_the_energy(db, iot, rescore):
    afternoon = await make_afternoon_with_outing(db, with_receiving=True)
    player_id, outing_id = afternoon.player.id, afternoon.outing.id
    energy_before = afternoon.player.comm_energy
    gained_before = (await _snapshot(db))[0][0][4]
    saved = await game_settings.save(db, iot, {"wifi_weak_dbm": -60}, "streng", Recalculate.ALL)
    assert (saved.version, saved.recalculated, saved.skipped_receiving) == (1, 1, 1)
    db.expire_all()
    player = await db.get(Player, player_id)
    assert player is not None and player.comm_energy == energy_before
    result = await db.scalar(select(OutingResult).where(OutingResult.outing_id == outing_id))
    assert result is not None
    assert (result.settings_version, result.energy_gained) == (1, gained_before)
    rescore.assert_awaited_once()


async def test_api_put_recalculate_all(client, db, rescore):
    await make_afternoon_with_outing(db)
    response = await client.put(BASE, json={"values": {"sats_full": 7}, "recalculate": "all"})
    assert response.json() == {"version": 1, "recalculated": 1, "skipped_receiving": 0}
    rescore.assert_awaited_once()


async def test_api_read_active_version(client, db):
    await make_game_settings(db, {"sats_full": 7}, 1, note="meer satellieten")
    body = (await client.get(BASE)).json()
    assert (body["version"], body["note"]) == (1, "meer satellieten")
    assert next(s for s in body["settings"] if s["key"] == "sats_full")["value"] == 7
