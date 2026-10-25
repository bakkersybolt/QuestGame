"""The game map of the play area: "Voorstel maken", the SVG map and `playfield.json` (`/api/v1/play-area`).

Fundament (sprint 2, fase 1): stubs that answer 501, with the contract (response models, error code table
of the sprint 2 build plan). Track A builds them on `app/services/play_area_map.py`.
"""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import Response

from app.api.deps import DbSession
from app.schemas.play_area import MapRefreshResult
from app.schemas.playfield import Playfield
from app.services.http import HttpClient

router = APIRouter()

# Texts (error code table, sprint 2 build plan); the frontend shows its own texts from PLAY_AREA_MESSAGES
NO_BOUNDARY = "Teken eerst je speelveld"
OVERPASS_FAILED = "De kaart kon niet worden opgehaald, probeer het later opnieuw"
NOT_BUILT = "Nog niet gebouwd"


def _not_built() -> HTTPException:
    return HTTPException(status.HTTP_501_NOT_IMPLEMENTED, NOT_BUILT)


@router.post(
    "/map/refresh",
    response_model=MapRefreshResult,
    summary="Voorstel maken: OSM ophalen en doelen voorstellen",
    responses={
        409: {"description": NO_BOUNDARY},
        502: {"description": f"{OVERPASS_FAILED} (alle Overpass-servers, 60 s per server)"},
    },
)
async def refresh_map(db: DbSession, http: HttpClient) -> MapRefreshResult:
    """Fetch OSM around the base, store the OSM layer and merge the proposed targets (at most 20, only inside
    the polygon; targets with `user_edited` or `dismissed` are left alone)."""
    raise _not_built()


@router.get(
    "/map.svg",
    response_class=Response,
    summary="De game-map als SVG",
    responses={
        200: {"content": {"image/svg+xml": {"schema": {"type": "string"}}}, "description": "De kaart"},
        409: {"description": NO_BOUNDARY},
    },
)
async def get_map_svg(db: DbSession) -> Response:
    raise _not_built()


@router.get(
    "/playfield.json",
    response_model=Playfield,
    summary="Het speelveld als playfield.json",
    responses={409: {"description": NO_BOUNDARY}},
)
async def get_playfield(db: DbSession) -> Playfield:
    raise _not_built()
