"""The one play area: its boundary, address search and its places (`/api/v1/play-area`).

Thin HTTP layer: the rules live in `app/services/play_area.py`; status codes and texts follow the error code
table in the sprint 1 build plan.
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
from app.services import play_area as service
from app.services.geocoding import search_address
from app.services.http import ExternalServiceError, HttpClient

router = APIRouter()

# Texts for the user (error code table, sprint 1 build plan)
CHECK_INPUT = "Controleer de invoer"
NOT_FOUND = "Niet gevonden"
NO_BOUNDARY = "Teken eerst je speelveld"
OUTSIDE_BOUNDARY = "Deze plek ligt buiten het speelveld"
OSM_PLACE_DELETE = "Een plek uit OpenStreetMap kun je alleen uitzetten"
GEOCODE_FAILED = "Het adres kon niet worden gezocht, probeer het later opnieuw"
OVERPASS_FAILED = "De plekken konden niet worden opgehaald, probeer het later opnieuw"


async def _place_read(db: DbSession, place_id: int) -> PlaceRead:
    """The target as it appears in the full list (with its number)."""
    play_area = await service.get_play_area(db)
    base = service.resolve_base(play_area)
    return next(p for p in service.build_place_reads(play_area.places, base) if p.id == place_id)


@router.get("", response_model=PlayAreaRead, summary="Het speelveld met alle plekken")
async def get_play_area(db: DbSession) -> PlayAreaRead:
    return service.build_play_area_read(await service.get_play_area(db))


@router.put(
    "",
    response_model=PlayAreaRead,
    summary="Naam, veelhoek, adres, basis, straal en marge opslaan",
    responses={
        422: {
            "description": f"{CHECK_INPUT} (ongeldige veelhoek; radius_m buiten 20-150; "
            "marge <= 0 of >= straal; "
            "alleen base_lat of alleen base_lon; naam leeg of te lang)"
        }
    },
)
async def update_play_area(payload: PlayAreaUpdate, db: DbSession) -> PlayAreaRead:
    """Places outside the new boundary are switched off; places inside are not switched on again."""
    # Fundament (sprint 2, fase 1): only name and boundary are saved; a left-out one stays as it is. Track B
    # adds address, base, radius and margin (PATCH semantics in the build plan).
    current = await service.get_play_area(db)
    name = payload.name if payload.name is not None else current.name
    boundary = payload.boundary.model_dump() if payload.boundary is not None else current.boundary
    if boundary is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{CHECK_INPUT}: teken eerst een grens")
    try:
        play_area = await service.update_play_area(db, name, boundary)
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, f"{CHECK_INPUT}: {exc}") from exc
    return service.build_play_area_read(play_area)


@router.get(
    "/geocode",
    response_model=list[GeocodeResult],
    summary="Adres zoeken (Nominatim)",
    responses={
        422: {"description": "Zoekterm korter dan 3 tekens"},
        502: {"description": GEOCODE_FAILED},
    },
)
async def geocode(
    q: Annotated[str, Query(min_length=3, max_length=200)], http: HttpClient
) -> list[GeocodeResult]:
    """At most 5 results, possibly none. Stores nothing; only moves the map."""
    try:
        return await search_address(q, http)
    except ExternalServiceError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, GEOCODE_FAILED) from exc


@router.post(
    "/places/fetch-osm",
    response_model=FetchOsmResult,
    summary="Plekken ophalen uit OpenStreetMap",
    responses={
        409: {"description": NO_BOUNDARY},
        502: {"description": OVERPASS_FAILED},
    },
)
async def fetch_osm_places(db: DbSession, http: HttpClient) -> FetchOsmResult:
    """Adds only new places (by `osm_id`), at most 100 per call, and only inside the boundary."""
    try:
        added, play_area = await service.fetch_osm_places(db, http)
    except service.NoBoundaryError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, NO_BOUNDARY) from exc
    except ExternalServiceError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, OVERPASS_FAILED) from exc
    places = service.build_place_reads(play_area.places, service.resolve_base(play_area))
    return FetchOsmResult(added=added, places=places)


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
    try:
        place = await service.add_custom_place(db, payload.name, payload.lat, payload.lon)
    except service.NoBoundaryError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, NO_BOUNDARY) from exc
    except service.OutsideBoundaryError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, OUTSIDE_BOUNDARY) from exc
    return await _place_read(db, place.id)


@router.patch(
    "/places/{place_id}",
    response_model=PlaceRead,
    summary="Doel aan- of uitzetten, hernoemen, verslepen of van soort veranderen",
    responses={
        404: {"description": NOT_FOUND},
        422: {
            "description": f"Een veld is null, alleen lat of lon, of verslepen/aanzetten: {OUTSIDE_BOUNDARY}"
        },
    },
)
async def update_place(place_id: int, payload: PlaceUpdate, db: DbSession) -> PlaceRead:
    """A left-out field stays as it is (`exclude_unset`)."""
    try:
        place = await service.update_place(db, place_id, payload.model_dump(exclude_unset=True))
    except service.PlaceNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from exc
    except service.OutsideBoundaryError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, OUTSIDE_BOUNDARY) from exc
    return await _place_read(db, place.id)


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
    try:
        await service.delete_place(db, place_id)
    except service.PlaceNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from exc
    except service.OsmPlaceNotDeletableError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, OSM_PLACE_DELETE) from exc
