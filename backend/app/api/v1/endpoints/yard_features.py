"""Yard features of the play area (`/api/v1/play-area/yard-features`).

Thin HTTP layer: the rules live in `app/services/yard_features.py`; status codes and texts follow the error
code table of the sprint 2 build plan.
"""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession
from app.schemas.yard_feature import YardFeatureCreate, YardFeatureRead, YardFeatureUpdate
from app.services import yard_features as service
from app.services.play_area import NoBoundaryError, build_yard_feature_read

router = APIRouter()

CHECK_INPUT = "Controleer de invoer"
NOT_FOUND = "Niet gevonden"
NO_BOUNDARY = "Teken eerst je speelveld"
INVALID = (
    "geometrie past niet bij de soort, ongeldige geometrie, of kroonstraal buiten 0,5-15 of bij een niet-boom"
)


@router.get("", response_model=list[YardFeatureRead], summary="Alle erf-onderdelen")
async def list_yard_features(db: DbSession) -> list[YardFeatureRead]:
    return [build_yard_feature_read(f) for f in await service.list_yard_features(db)]


@router.post(
    "",
    response_model=YardFeatureRead,
    status_code=status.HTTP_201_CREATED,
    summary="Een onderdeel uit het palet toevoegen",
    responses={409: {"description": NO_BOUNDARY}, 422: {"description": f"{CHECK_INPUT} ({INVALID})"}},
)
async def create_yard_feature(payload: YardFeatureCreate, db: DbSession) -> YardFeatureRead:
    """May lie outside the polygon: a drawing, not a target."""
    try:
        feature = await service.create_yard_feature(db, payload.model_dump(mode="json"))
    except NoBoundaryError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, NO_BOUNDARY) from exc
    except service.InvalidYardFeatureError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{CHECK_INPUT}: {exc}") from exc
    return build_yard_feature_read(feature)


@router.patch(
    "/{feature_id}",
    response_model=YardFeatureRead,
    summary="Verschuiven, vervormen, soort, label, kroonstraal of 'Nog controleren' wijzigen",
    responses={
        404: {"description": NOT_FOUND},
        422: {"description": f"{CHECK_INPUT} ({INVALID}; of een andere geometriesoort zonder geometry)"},
    },
)
async def update_yard_feature(feature_id: int, payload: YardFeatureUpdate, db: DbSession) -> YardFeatureRead:
    """PATCH semantics: left out = unchanged, `label: null` clears, `crown_radius_m: null` = 2.5."""
    try:
        feature = await service.update_yard_feature(
            db, feature_id, payload.model_dump(mode="json", exclude_unset=True)
        )
    except service.YardFeatureNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from exc
    except service.InvalidYardFeatureError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{CHECK_INPUT}: {exc}") from exc
    return build_yard_feature_read(feature)


@router.delete(
    "/{feature_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Een onderdeel verwijderen",
    responses={404: {"description": NOT_FOUND}},
)
async def delete_yard_feature(feature_id: int, db: DbSession) -> None:
    try:
        await service.delete_yard_feature(db, feature_id)
    except service.YardFeatureNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from exc
