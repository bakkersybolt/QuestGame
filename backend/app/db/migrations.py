"""Database migrations at startup (Alembic), because the deploy files may not change (sprint 2 build plan).

- A database without `alembic_version` but with `play_areas` was made by `create_all` in sprint 1: it gets
  `0001_baseline` stamped first.
- Then `upgrade head`.
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncEngine

from app.db.session import engine as app_engine

logger = logging.getLogger(__name__)

BACKEND_DIR = Path(__file__).resolve().parents[2]
BASELINE = "0001_baseline"


def alembic_config(connection: Connection | None = None) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    if connection is not None:
        config.attributes["connection"] = connection
    return config


def _migrate(connection: Connection) -> None:
    tables = set(inspect(connection).get_table_names())
    config = alembic_config(connection)
    if "alembic_version" not in tables and "play_areas" in tables:
        logger.info("Database from create_all (sprint 1): stamping %s", BASELINE)
        command.stamp(config, BASELINE)
    command.upgrade(config, "head")


async def run_migrations(engine: AsyncEngine | None = None) -> None:
    """Bring the database to the newest revision (stamping a sprint 1 database first)."""
    async with (engine or app_engine).begin() as connection:
        await connection.run_sync(_migrate)
