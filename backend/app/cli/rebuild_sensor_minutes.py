"""Builds `sensor_minutes` again from `log_chunks` with the active game settings (docs/beheer.md).

cd backend && .venv/bin/python -m app.cli.rebuild_sensor_minutes [--device <device_id>]
"""

import argparse
import asyncio
import sys

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.device import Device
from app.services import sensor_minutes
from app.services.game_settings_defs import active_settings


async def run(db: AsyncSession, device_id: str | None) -> int:
    """Rebuilds and commits; returns the number of minutes. Raises LookupError for an unknown device."""
    device_pk: int | None = None
    if device_id is not None:
        device_pk = await db.scalar(select(Device.id).where(Device.device_id == device_id))
        if device_pk is None:
            raise LookupError(device_id)
    _, cfg = await active_settings(db)
    count = await sensor_minutes.rebuild(db, device_pk, cfg)
    await db.commit()
    return count


async def _main(device_id: str | None) -> int:
    from app.db.session import async_session_maker, engine

    try:
        async with async_session_maker() as db:
            try:
                count = await run(db, device_id)
            except LookupError:
                print(f"Apparaat '{device_id}' bestaat niet.", file=sys.stderr)
                return 1
    finally:
        await engine.dispose()
    print(f"{count} minuten opnieuw opgebouwd.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bouw sensor_minutes opnieuw op uit log_chunks.")
    parser.add_argument("--device", help="device_id van één communicator (standaard: alle)")
    args = parser.parse_args(argv)
    return asyncio.run(_main(args.device))


if __name__ == "__main__":
    sys.exit(main())
