"""Startup: there is always exactly one play area. Created without a boundary when it is missing."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.play_area import PlayArea

DEFAULT_NAME = "Speelveld"


async def ensure_play_area(session: AsyncSession) -> PlayArea:
    """The play area; created (name "Speelveld", no boundary, default center) if there is none yet."""
    play_area = await session.scalar(select(PlayArea).order_by(PlayArea.id).limit(1))
    if play_area is None:
        play_area = PlayArea(
            name=DEFAULT_NAME,
            boundary=None,
            center_lat=settings.DEFAULT_CENTER_LAT,
            center_lon=settings.DEFAULT_CENTER_LON,
        )
        session.add(play_area)
        await session.commit()
        await session.refresh(play_area)
    return play_area


def check_auth_settings() -> None:
    """Refuse to start without a password outside development; otherwise the app would be open to all."""
    if not settings.APP_PASSWORD and not settings.DEBUG:
        raise RuntimeError(
            "APP_PASSWORD is leeg terwijl DEBUG uit staat: de app zou zonder wachtwoord online staan. "
            "Zet APP_PASSWORD (productie: in het GitHub-secret APP_SECRETS), of DEBUG=true voor lokaal."
        )
