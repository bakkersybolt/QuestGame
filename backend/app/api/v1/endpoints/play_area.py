"""The one play area: its boundary, address search and its places (`/api/v1/play-area`).

Fase 1 (fundament): stubs with the final contract (response models, status codes, error responses from the
error code table in the sprint 1 build plan). Every endpoint answers 501 until track A builds it.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import DbSession
from app.schemas.play_area import (
    FetchOsmResult,
    GeocodeResult,
    PlaceCreate,
    PlaceRead,
    PlaceUpdate,
    PlayAreaRead,
    PlayAreaUpdate,
)

router = APIRouter()

# Texts for the user (error code table, sprint 1 build plan)
CHECK_INPUT = "Controleer de invoer"
NOT_FOUND = "Niet gevonden"
NO_BOUNDARY = "Teken eerst je speelveld"
OUTSIDE_BOUNDARY = "Deze plek ligt buiten het speelveld"
OSM_PLACE_DELETE = "Een plek uit OpenStreetMap kun je alleen uitzetten"
GEOCODE_FAILED = "Het adres kon niet worden gezocht, probeer het later opnieuw"
OVERPASS_FAILED = "De plekken konden niet worden opgehaald, probeer het later opnieuw"
NOT_BUILT = "Nog niet gebouwd"


def _not_built() -> HTTPException:
    return HTTPException(status.HTTP_501_NOT_IMPLEMENTED, NOT_BUILT)


@router.get("", response_model=PlayAreaRead, summary="Het speelveld met alle plekken")
async def get_play_area(db: DbSession) -> PlayAreaRead:
    raise _not_built()


@router.put(
    "",
    response_model=PlayAreaRead,
    summary="Naam en grens opslaan",
    responses={422: {"description": f"{CHECK_INPUT} (ongeldige veelhoek, te groot, naam leeg of te lang)"}},
)
async def update_play_area(payload: PlayAreaUpdate, db: DbSession) -> PlayAreaRead:
    """Places outside the new boundary are switched off; places inside are not switched on again."""
    raise _not_built()


@router.get(
    "/geocode",
    response_model=list[GeocodeResult],
    summary="Adres zoeken (Nominatim)",
    responses={
        422: {"description": "Zoekterm korter dan 3 tekens"},
        502: {"description": GEOCODE_FAILED},
    },
)
async def geocode(q: Annotated[str, Query(min_length=3, max_length=200)]) -> list[GeocodeResult]:
    """At most 5 results, possibly none. Stores nothing; only moves the map."""
    raise _not_built()


@router.post(
    "/places/fetch-osm",
    response_model=FetchOsmResult,
    summary="Plekken ophalen uit OpenStreetMap",
    responses={
        409: {"description": NO_BOUNDARY},
        502: {"description": OVERPASS_FAILED},
    },
)
async def fetch_osm_places(db: DbSession) -> FetchOsmResult:
    """Adds only new places (by `osm_id`), at most 100 per call, and only inside the boundary."""
    raise _not_built()


@router.post(
    "/places",
    response_model=PlaceRead,
    status_code=status.HTTP_201_CREATED,
    summary="Eigen plek toevoegen",
    responses={
        409: {"description": NO_BOUNDARY},
        422: {"description": f"{OUTSIDE_BOUNDARY}, of de naam is leeg of te lang"},
    },
)
async def create_place(payload: PlaceCreate, db: DbSession) -> PlaceRead:
    raise _not_built()


@router.patch(
    "/places/{place_id}",
    response_model=PlaceRead,
    summary="Plek aan- of uitzetten of hernoemen",
    responses={
        404: {"description": NOT_FOUND},
        422: {
            "description": f"`name` of `enabled` is null, de naam is leeg, of aanzetten: {OUTSIDE_BOUNDARY}"
        },
    },
)
async def update_place(place_id: int, payload: PlaceUpdate, db: DbSession) -> PlaceRead:
    """A left-out field stays as it is (`exclude_unset`)."""
    raise _not_built()


@router.delete(
    "/places/{place_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eigen plek verwijderen",
    responses={
        404: {"description": NOT_FOUND},
        409: {"description": OSM_PLACE_DELETE},
    },
)
async def delete_place(place_id: int, db: DbSession) -> None:
    raise _not_built()
