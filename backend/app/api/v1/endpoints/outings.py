"""Outings (#6 Rondjes, #7 Rondje): the list, one outing, and evaluating it again. Admin only.

Stubs from the sprint 6 foundation (501); track A builds them. `POST /outings/{id}/evaluate` recalculates
only the measurement and the details (`measure_outing` + `evaluate_outing(first_time=False)`): energy and
quest changes happen once, at the first evaluation.
"""

from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import DbSession, Iot, not_built
from app.schemas.outing import OUTINGS_MAX_LIMIT, OUTINGS_PAGE_SIZE, OutingList, OutingRead

router = APIRouter()

OUTING_NOT_FOUND = "Dit rondje bestaat niet meer"
OUTING_RECEIVING = "Dit rondje loopt nog. Wacht tot alle stukken binnen zijn"
NOT_BUILT_A = {501: {"description": "Nog niet gebouwd (sprint 6, track A)"}}


@router.get(
    "",
    response_model=OutingList,
    summary="Rondjes, nieuwste eerst",
    responses={
        422: {"description": f"limit groter dan {OUTINGS_MAX_LIMIT} of offset kleiner dan 0"},
        **NOT_BUILT_A,
    },
)
async def list_outings(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=OUTINGS_MAX_LIMIT)] = OUTINGS_PAGE_SIZE,
    offset: Annotated[int, Query(ge=0)] = 0,
    device: Annotated[str | None, Query(description="Alleen de rondjes van dit apparaat (device_id)")] = None,
) -> OutingList:
    """Sorted by `started_at` descending, then `id` descending; `total` counts all (with the filter)."""
    raise not_built()


@router.get(
    "/{outing_id}",
    response_model=OutingRead,
    summary="Eén rondje met resultaat en tijdlijn",
    responses={404: {"description": OUTING_NOT_FOUND}, **NOT_BUILT_A},
)
async def get_outing(outing_id: int, db: DbSession) -> OutingRead:
    raise not_built()


@router.post(
    "/{outing_id}/evaluate",
    response_model=OutingRead,
    summary="Rondje opnieuw berekenen",
    responses={
        404: {"description": OUTING_NOT_FOUND},
        409: {"description": f"{OUTING_RECEIVING} (status receiving)"},
        **NOT_BUILT_A,
    },
)
async def reevaluate_outing(outing_id: int, db: DbSession, iot: Iot) -> OutingRead:
    """Measures the outing again and replaces the measurement and details; never changes energy or quests."""
    raise not_built()
