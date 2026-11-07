"""Evaluating an outing (track B, sprint 6): the quest per type, energy in proportion, follow-up, the series
after the first contact, the first contact itself and 100%.

Stub of the sprint 6 foundation: the signature is the link with track A, which calls it from `close_outing`
(first_time=True) and from POST /outings/{id}/evaluate (first_time=False).
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.iot.service import IotService
from app.models.outing import Outing, OutingResult
from app.schemas.outing import OutingMeasurement


async def evaluate_outing(
    db: AsyncSession,
    iot: IotService,
    outing: Outing,
    measurement: OutingMeasurement,
    *,
    first_time: bool,
) -> OutingResult:
    """Writes the OutingResult of `outing` from `measurement` and sets the outing to `evaluated`.

    first_time=True: also the energy, the quest status, a follow-up or the next step of the series, the
    first contact and 100% (once each). first_time=False (a recalculation): only the measurement and the
    details; energy, quests and messages stay as they are.
    """
    raise NotImplementedError("evaluate_outing: sprint 6, track B")
