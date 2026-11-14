"""#12 Metingen (sprint 6b, plak 33; admin only): the tiles "Nu" and the timeline.

Stubs of the foundation (501); track B builds them in app/services/metrics.py. Error codes: build plan sprint
6b, foutcodetabel.
"""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.deps import ADMIN_ONLY, DbSession, not_built
from app.schemas.metrics import MetricsNowRead, Resolution, TimelineRead

router = APIRouter()

DEVICE_GONE = "Deze communicator bestaat niet meer."
ADMIN_RESPONSES: dict[int | str, dict[str, str]] = {
    status.HTTP_403_FORBIDDEN: {"description": ADMIN_ONLY},
    status.HTTP_501_NOT_IMPLEMENTED: {"description": "Nog niet gebouwd"},
}


@router.get("/now", response_model=MetricsNowRead, summary="De tegels 'Nu'", responses=ADMIN_RESPONSES)
async def metrics_now(db: DbSession) -> MetricsNowRead:
    """Communicator, energy (with the last change), open quest, battery and the components that are not ok."""
    raise not_built()


@router.get(
    "/timeline",
    response_model=TimelineRead,
    summary="De tijdlijn",
    responses={**ADMIN_RESPONSES, status.HTTP_404_NOT_FOUND: {"description": DEVICE_GONE}},
)
async def metrics_timeline(
    db: DbSession,
    from_: Annotated[datetime, Query(alias="from")],
    to: datetime,
    device: str | None = None,
    resolution: Resolution | None = None,
) -> TimelineRead:
    """Sensors, derived values, game events and the quests that come next for [from, to) (no time limit).
    `device` = device_id (default the one communicator); `resolution` default by the length of the period."""
    raise not_built()
