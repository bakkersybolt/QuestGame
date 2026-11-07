"""Outings from the log (track A, sprint 6): cutting outings from the log chunks and measuring them.

Stub of the sprint 6 foundation: the signature of `measure_outing` is the link between track A (measuring)
and track B (`evaluate_outing` in app/services/evaluation.py).
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.outing import Outing
from app.schemas.outing import OutingMeasurement


async def measure_outing(db: AsyncSession, outing: Outing) -> OutingMeasurement:
    """Outdoor seconds, steps, runs, the smallest target distance, the longest still stretch and the timeline
    of one outing, from its log chunks and the weather (Open-Meteo)."""
    raise NotImplementedError("measure_outing: sprint 6, track A")
