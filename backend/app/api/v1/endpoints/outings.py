"""Outings (#6 Rondjes, #7 Rondje): the list, one outing, and evaluating it again. Admin only.

`POST /outings/{id}/evaluate` recalculates only the measurement and the details (`measure_outing` +
`evaluate_outing(first_time=False)`): energy and quest changes happen once, at the first evaluation.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import DbSession, Iot
from app.models.device import Device
from app.models.outing import Outing, OutingResult, OutingStatus
from app.models.quest import Quest
from app.schemas.console import QuestRead
from app.schemas.outing import (
    OUTINGS_MAX_LIMIT,
    OUTINGS_PAGE_SIZE,
    OutingList,
    OutingListItem,
    OutingRead,
    OutingResultRead,
    TimelineMinute,
)
from app.services import evaluation
from app.services.outings import chunks_received, measure_outing

router = APIRouter()

OUTING_NOT_FOUND = "Dit rondje bestaat niet meer"
OUTING_RECEIVING = "Dit rondje loopt nog. Wacht tot alle stukken binnen zijn"


@router.get(
    "",
    response_model=OutingList,
    summary="Rondjes, nieuwste eerst",
    responses={422: {"description": f"limit groter dan {OUTINGS_MAX_LIMIT} of offset kleiner dan 0"}},
)
async def list_outings(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=OUTINGS_MAX_LIMIT)] = OUTINGS_PAGE_SIZE,
    offset: Annotated[int, Query(ge=0)] = 0,
    device: Annotated[str | None, Query(description="Alleen de rondjes van dit apparaat (device_id)")] = None,
) -> OutingList:
    """Sorted by `started_at` descending, then `id` descending; `total` counts all (with the filter)."""
    filters = [Device.device_id == device] if device is not None else []
    total = await db.scalar(
        select(func.count(Outing.id)).join(Device, Device.id == Outing.device_pk).where(*filters)
    )
    rows = (
        await db.execute(
            select(Outing, Device, OutingResult, Quest.quest_type)
            .join(Device, Device.id == Outing.device_pk)
            .outerjoin(OutingResult, OutingResult.outing_id == Outing.id)
            .outerjoin(Quest, Quest.id == Outing.quest_id)
            .where(*filters)
            .order_by(Outing.started_at.desc(), Outing.id.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()
    items = [
        OutingListItem(
            id=outing.id,
            device_id=dev.device_id,
            device_name=dev.name,
            status=OutingStatus(outing.status),
            started_at=outing.started_at,
            ended_at=outing.ended_at,
            quest_type=quest_type,
            outdoor_seconds=result.outdoor_seconds if result else None,
            run_count=len(result.runs) if result else None,
            passed=result.passed if result else None,
            fraction=result.fraction if result else None,
            energy_gained=result.energy_gained if result else None,
        )
        for outing, dev, result, quest_type in rows
    ]
    return OutingList(items=items, total=total or 0)


async def _get(db: AsyncSession, outing_id: int) -> Outing:
    outing = await db.get(Outing, outing_id)
    if outing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, OUTING_NOT_FOUND)
    return outing


async def build_outing_read(db: AsyncSession, outing: Outing) -> OutingRead:
    device = await db.get(Device, outing.device_pk)
    quest = await db.get(Quest, outing.quest_id) if outing.quest_id is not None else None
    result = await db.scalar(
        select(OutingResult)
        .where(OutingResult.outing_id == outing.id)
        .execution_options(populate_existing=True)
    )
    return OutingRead(
        id=outing.id,
        device_id=device.device_id if device else "",
        device_name=device.name if device else "",
        status=OutingStatus(outing.status),
        started_at=outing.started_at,
        ended_at=outing.ended_at,
        quest=QuestRead.model_validate(quest) if quest is not None else None,
        result=OutingResultRead.model_validate(result) if result is not None else None,
        timeline=[TimelineMinute.model_validate(m) for m in result.timeline] if result is not None else [],
        chunks_received=await chunks_received(db, outing),
    )


@router.get(
    "/{outing_id}",
    response_model=OutingRead,
    summary="Eén rondje met resultaat en tijdlijn",
    responses={404: {"description": OUTING_NOT_FOUND}},
)
async def get_outing(outing_id: int, db: DbSession) -> OutingRead:
    return await build_outing_read(db, await _get(db, outing_id))


@router.post(
    "/{outing_id}/evaluate",
    response_model=OutingRead,
    summary="Rondje opnieuw berekenen",
    responses={
        404: {"description": OUTING_NOT_FOUND},
        409: {"description": f"{OUTING_RECEIVING} (status receiving)"},
    },
)
async def reevaluate_outing(outing_id: int, db: DbSession, iot: Iot) -> OutingRead:
    """Measures the outing again and replaces the measurement and details; never changes energy or quests."""
    outing = await _get(db, outing_id)
    if outing.status == OutingStatus.RECEIVING:
        raise HTTPException(status.HTTP_409_CONFLICT, OUTING_RECEIVING)
    measurement = await measure_outing(db, outing)
    await evaluation.evaluate_outing(db, iot, outing, measurement, first_time=False)
    await db.commit()
    await db.refresh(outing)
    return await build_outing_read(db, outing)
