"""Alembic migrations on a real Postgres database: `upgrade head` gives exactly the models (`alembic check`),
from an empty database and from a database that `create_all` made in sprint 1.

The Postgres tests are skipped without `TEST_DATABASE_URL` (name with "test"; it is emptied):
`TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgrespassword@localhost:5434/questgame_<naam>_test`,
in the environment or in `backend/.env` (the environment wins), so the pre-commit hook runs them too.
"""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from dotenv import dotenv_values
from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.db.base import Base
from app.db.migrations import BASELINE, alembic_config, run_migrations

BACKEND_ENV = Path(__file__).resolve().parents[1] / ".env"


def _test_database_url(env_file: Path = BACKEND_ENV) -> str:
    """From the environment, else from backend/.env; "" when neither has it."""
    if os.environ.get("TEST_DATABASE_URL"):
        return os.environ["TEST_DATABASE_URL"]
    if env_file.is_file():
        return dotenv_values(env_file).get("TEST_DATABASE_URL") or ""
    return ""


TEST_DATABASE_URL = _test_database_url()

needs_postgres = pytest.mark.skipif(
    "test" not in TEST_DATABASE_URL.rsplit("/", 1)[-1], reason="TEST_DATABASE_URL (with 'test') not set"
)


def _differences(connection: Connection) -> list:
    return compare_metadata(MigrationContext.configure(connection), Base.metadata)


def _reset(connection: Connection) -> None:
    connection.execute(text("DROP SCHEMA public CASCADE"))
    connection.execute(text("CREATE SCHEMA public"))


def _sprint1_schema(connection: Connection) -> None:
    """The sprint 1 schema as create_all left it: the baseline tables, without alembic_version."""
    command.upgrade(alembic_config(connection), BASELINE)
    connection.execute(text("DROP TABLE alembic_version"))
    connection.execute(
        text("INSERT INTO play_areas (name, center_lat, center_lon) VALUES ('Speelveld', 52.13, 5.29)")
    )
    connection.execute(
        text(
            "INSERT INTO places (play_area_id, name, kind, lat, lon, source, enabled) "
            "VALUES (1, 'Eik', 'custom', 52.13, 5.29, 'custom', true)"
        )
    )


@pytest.fixture
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with engine.begin() as connection:
        await connection.run_sync(_reset)
    yield engine
    async with engine.begin() as connection:
        await connection.run_sync(_reset)
    await engine.dispose()


@needs_postgres
async def test_upgrade_from_empty_matches_the_models(engine):
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []
        version = await connection.scalar(text("SELECT version_num FROM alembic_version"))
    assert version == "0009_metrics"


@needs_postgres
async def test_upgrade_from_sprint1_create_all_keeps_the_data(engine):
    async with engine.begin() as connection:
        await connection.run_sync(_sprint1_schema)
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []
        area = (await connection.execute(text("SELECT radius_m, warning_margin_m FROM play_areas"))).one()
        place = (await connection.execute(text("SELECT name, user_edited, dismissed FROM places"))).one()
        tables = await connection.run_sync(lambda c: set(inspect(c).get_table_names()))
    assert tuple(area) == (50, 10)
    assert tuple(place) == ("Eik", False, False)
    assert "yard_features" in tables


def _device_before_onboarding(connection: Connection) -> None:
    """A device as sprint 4 left it (migration 0005), before the onboarding columns."""
    command.upgrade(alembic_config(connection), "0005_device_components")
    connection.execute(text("INSERT INTO devices (device_id, name, online) VALUES ('kas', 'Kas', false)"))


@needs_postgres
async def test_upgrade_to_onboarding_keeps_devices_unlinked(engine):
    async with engine.begin() as connection:
        await connection.run_sync(_device_before_onboarding)
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []
        device = (await connection.execute(text("SELECT login_code, player_id, mode FROM devices"))).one()
    assert tuple(device) == (None, None, "unlinked")


def _device_before_compass(connection: Connection) -> None:
    """A device as sprint 5 left it (migration 0006), before devices.compass_mode."""
    command.upgrade(alembic_config(connection), "0006_onboarding")
    connection.execute(text("INSERT INTO devices (device_id, name, online) VALUES ('kas', 'Kas', false)"))


@needs_postgres
async def test_upgrade_to_compass_points_existing_devices_to_the_quest(engine):
    async with engine.begin() as connection:
        await connection.run_sync(_device_before_compass)
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []
        compass_mode = await connection.scalar(text("SELECT compass_mode FROM devices"))
    assert compass_mode == "quest"


OUTING_TABLES = {"log_sessions", "log_chunks", "outings", "outing_results"}


def _device_before_outings(connection: Connection) -> None:
    """A device and a quest as sprint 5b left them (migration 0007), before the log and the outings."""
    command.upgrade(alembic_config(connection), "0007_compass")
    connection.execute(text("INSERT INTO devices (device_id, name, online) VALUES ('kas', 'Kas', false)"))


def _tables(connection: Connection) -> set[str]:
    return set(inspect(connection).get_table_names())


def _downgrade_to_compass(connection: Connection) -> None:
    command.downgrade(alembic_config(connection), "0007_compass")


@needs_postgres
async def test_outings_upgrade_and_downgrade(engine):
    async with engine.begin() as connection:
        await connection.run_sync(_device_before_outings)
    await run_migrations(engine)
    async with engine.begin() as connection:
        assert await connection.run_sync(_differences) == []
        assert await connection.run_sync(_tables) >= OUTING_TABLES
        session = await connection.scalar(
            text("INSERT INTO log_sessions (device_pk, session_id) VALUES (1, '3f9a1c2e') RETURNING id")
        )
        await connection.execute(
            text(
                "INSERT INTO log_chunks (log_session_id, seq, start_ms, payload, received_at) "
                "VALUES (:session, 0, 4294967295, '{}', now())"
            ),
            {"session": session},
        )
        outing = await connection.scalar(
            text(
                "INSERT INTO outings (device_pk, log_session_id, started_at) VALUES (1, :session, now()) "
                "RETURNING status"
            ),
            {"session": session},
        )
        assert outing == "receiving"
    async with engine.begin() as connection:
        await connection.run_sync(_downgrade_to_compass)
        assert not OUTING_TABLES & await connection.run_sync(_tables)
        assert await connection.scalar(text("SELECT device_id FROM devices")) == "kas"
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []


@needs_postgres
async def test_deleting_a_device_cascades_to_its_log_and_outings(engine):
    await run_migrations(engine)
    async with engine.begin() as connection:
        await connection.execute(
            text("INSERT INTO devices (device_id, name, online) VALUES ('kas', 'Kas', false)")
        )
        await connection.execute(text("INSERT INTO log_sessions (device_pk, session_id) VALUES (1, 'aa')"))
        await connection.execute(
            text(
                "INSERT INTO log_chunks (log_session_id, seq, start_ms, payload, received_at) "
                "VALUES (1, 0, 0, '{}', now())"
            )
        )
        await connection.execute(text("INSERT INTO outings (device_pk, started_at) VALUES (1, now())"))
        await connection.execute(
            text(
                "INSERT INTO outing_results (outing_id, outdoor_seconds, steps, runs, details, timeline) "
                "VALUES (1, 0, 0, '[]', '[]', '[]')"
            )
        )
        await connection.execute(text("DELETE FROM devices"))
        for table in OUTING_TABLES:
            assert await connection.scalar(text(f"SELECT count(*) FROM {table}")) == 0, table


def test_test_database_url_falls_back_to_backend_env(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    env.write_text("TEST_DATABASE_URL=postgresql+asyncpg://u:p@localhost:5434/questgame_x_test\n")
    monkeypatch.delenv("TEST_DATABASE_URL", raising=False)
    assert _test_database_url(env).endswith("/questgame_x_test")
    assert _test_database_url(tmp_path / "missing.env") == ""
    monkeypatch.setenv("TEST_DATABASE_URL", "postgresql+asyncpg://u:p@localhost:5434/from_env_test")
    assert _test_database_url(env).endswith("/from_env_test")


@needs_postgres
async def test_running_twice_changes_nothing(engine):
    await run_migrations(engine)
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []


async def test_upgrade_on_sqlite_matches_the_models(tmp_path):
    """The e2e backend runs the migrations on SQLite (playwright.config.ts)."""
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'e2e.sqlite'}", poolclass=NullPool)
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []
    await engine.dispose()


METRICS_TABLES = {"game_events", "sensor_minutes", "game_settings"}


def _game_before_metrics(connection: Connection) -> None:
    """A player as sprint 6 left it (migration 0008): onboarded, the first quest done (+30) with a result,
    the series step open, a cancelled test quest, two messages and the buddy revealed."""
    command.upgrade(alembic_config(connection), "0008_outings")
    statements = [
        "INSERT INTO players (id, name, comm_energy, buddy_element, onboarded_at) "
        "VALUES (1, 'Speler', 35, 'wind', '2026-11-01 10:00+00')",
        "INSERT INTO devices (id, device_id, name, online, player_id, mode) "
        "VALUES (1, 'comm-1', 'Comm', false, 1, 'low_energy')",
        "INSERT INTO quests (id, player_id, source, quest_type, params, instruction, energy_reward, status, "
        "created_at, updated_at) VALUES "
        "(1, 1, 'onboarding', 'run_intervals', '{}', 'Ren', 30, 'completed', "
        "'2026-11-01 10:00+00', '2026-11-02 12:00+00'), "
        "(2, 1, 'onboarding', 'be_outside', '{}', 'Buiten', 25, 'open', "
        "'2026-11-01 11:05+00', '2026-11-01 11:05+00'), "
        "(3, 1, 'test', 'go_to_place', '{}', 'Ga', 10, 'cancelled', "
        "'2026-11-01 10:30+00', '2026-11-01 10:40+00')",
        "INSERT INTO outings (id, device_pk, quest_id, started_at, status) "
        "VALUES (1, 1, 1, '2026-11-01 10:45+00', 'evaluated')",
        "INSERT INTO outing_results (outing_id, outdoor_seconds, steps, runs, details, timeline, passed, "
        "energy_gained, created_at) VALUES (1, 600, 0, '[]', '[]', '[]', true, 30, '2026-11-01 11:05+00')",
        "INSERT INTO messages (id, player_id, text, created_at) VALUES "
        "(1, 1, 'laag', '2026-11-01 10:00+00'), (2, 1, 'contact', '2026-11-01 11:05+00')",
        "INSERT INTO guardians (player_id, element, status, revealed_at) "
        "VALUES (1, 'wind', 'offline', '2026-11-01 11:05+00')",
    ]
    for statement in statements:
        connection.execute(text(statement))


def _downgrade_to_outings(connection: Connection) -> None:
    command.downgrade(alembic_config(connection), "0008_outings")


@needs_postgres
async def test_metrics_upgrade_backfills_game_events(engine):
    async with engine.begin() as connection:
        await connection.run_sync(_game_before_metrics)
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []
        rows = (
            await connection.execute(
                text(
                    "SELECT kind, energy_before, energy_after, quest_id, outing_id, message_id, "
                    "to_char(occurred_at AT TIME ZONE 'UTC', 'DD HH24:MI') FROM game_events ORDER BY id"
                )
            )
        ).all()
        version = await connection.scalar(text("SELECT settings_version FROM outing_results"))
    assert version == 0
    assert [tuple(row) for row in rows] == [
        ("energy_changed", None, 5, None, None, None, "01 10:00"),
        ("quest_opened", None, None, 1, None, None, "01 10:00"),
        ("message_received", None, None, None, None, 1, "01 10:00"),
        ("quest_opened", None, None, 3, None, None, "01 10:30"),
        ("quest_cancelled", None, None, 3, None, None, "01 10:40"),
        ("energy_changed", 5, 35, 1, 1, None, "01 11:05"),
        ("quest_completed", None, None, 1, 1, None, "01 11:05"),
        ("quest_opened", None, None, 2, None, None, "01 11:05"),
        ("message_received", None, None, None, None, 2, "01 11:05"),
        ("guardian_revealed", None, None, None, None, None, "01 11:05"),
    ]


@needs_postgres
async def test_metrics_downgrade_and_upgrade_again(engine):
    await run_migrations(engine)
    async with engine.begin() as connection:
        await connection.run_sync(_downgrade_to_outings)
        assert not METRICS_TABLES & await connection.run_sync(_tables)
    await run_migrations(engine)
    async with engine.connect() as connection:
        assert await connection.run_sync(_differences) == []
