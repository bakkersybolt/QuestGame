"""The opt-in fixture `frozen_now` freezes the Python clock and leaves async database work running."""

from datetime import datetime

from app.iot.handlers import utcnow


async def test_frozen_now_fixes_the_clock(frozen_now: datetime, db) -> None:
    await db.commit()  # the event loop and aiosqlite keep working under the frozen clock
    assert utcnow() == frozen_now
