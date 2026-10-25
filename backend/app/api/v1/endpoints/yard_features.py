"""Yard features of the play area (`/api/v1/play-area/yard-features`).

Fundament (sprint 2, fase 1): stubs that answer 501, with the contract (response models, error code table
of the sprint 2 build plan). Track B builds them on `app/services/yard_features.py`.
"""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession
from app.schemas.yard_feature import YardFeatureCreate, YardFeatureRead, YardFeatureUpdate

router = APIRouter()

CHECK_INPUT = "Controleer de invoer"
NOT_FOUND = "Niet gevonden"
NO_BOUNDARY = "Teken eerst je speelveld"
NOT_BUILT = "Nog niet gebouwd"
INVALID = (
    "geometrie past niet bij de soort, ongeldige geometrie, of kroonstraal buiten 0,5-15 of bij een niet-boom"
)


def _not_built() -> HTTPException:
    return HTTPException(status.HTTP_501_NOT_IMPLEMENTED, NOT_BUILT)


@router.get("", response_model=list[YardFeatureRead], summary="Alle erf-onderdelen")
async def list_yard_features(db: DbSession) -> list[YardFeatureRead]:
    raise _not_built()


@router.post(
    "",
    response_model=YardFeatureRead,
    status_code=status.HTTP_201_CREATED,
    summary="Een onderdeel uit het palet toevoegen",
    responses={409: {"description": NO_BOUNDARY}, 422: {"description": f"{CHECK_INPUT} ({INVALID})"}},
)
async def create_yard_feature(payload: YardFeatureCreate, db: DbSession) -> YardFeatureRead:
    """May lie outside the polygon: a drawing, not a target."""
    raise _not_built()


@router.patch(
    "/{feature_id}",
    response_model=YardFeatureRead,
    summary="Verschuiven, vervormen, soort, label, kroonstraal of 'Nog controleren' wijzigen",
    responses={
        404: {"description": NOT_FOUND},
        422: {
            "description": f"{CHECK_INPUT} ({INVALID}; of een andere geometriesoort zonder geometry)"
        },
    },
)
async def update_yard_feature(feature_id: int, payload: YardFeatureUpdate, db: DbSession) -> YardFeatureRead:
    """PATCH semantics: left out = unchanged, `label: null` clears, `crown_radius_m: null` = 2.5."""
    raise _not_built()


@router.delete(
    "/{feature_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Een onderdeel verwijderen",
    responses={404: {"description": NOT_FOUND}},
)
async def delete_yard_feature(feature_id: int, db: DbSession) -> None:
    raise _not_built()
