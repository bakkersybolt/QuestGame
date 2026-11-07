"""The game map of the play area: "Voorstel maken", the SVG map and `playfield.json` (`/api/v1/play-area`).

Thin routes on `app/services/play_area_map.py`; status codes follow the error code table of the sprint 2
build plan.
"""

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import Response

from app.api.deps import CurrentSession, DbSession
from app.core.security import Role
from app.schemas.play_area import MapRefreshResult
from app.schemas.playfield import Playfield
from app.services import play_area_map
from app.services.http import ExternalServiceError, HttpClient
from app.services.play_area import NoBoundaryError

router = APIRouter()
# Also for the player (#11 Kaart): registered with require_auth instead of require_admin
player_router = APIRouter()

# Texts (error code table, sprint 2 build plan); the frontend shows its own texts from PLAY_AREA_MESSAGES
NO_BOUNDARY = "Teken eerst je speelveld"
OVERPASS_FAILED = "De kaart kon niet worden opgehaald, probeer het later opnieuw"


def _no_boundary() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, NO_BOUNDARY)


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
    try:
        return await play_area_map.refresh_map(db, http)
    except NoBoundaryError as exc:
        raise _no_boundary() from exc
    except ExternalServiceError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, OVERPASS_FAILED) from exc


@player_router.get(
    "/map.svg",
    response_class=Response,
    summary="De game-map als SVG",
    responses={
        200: {"content": {"image/svg+xml": {"schema": {"type": "string"}}}, "description": "De kaart"},
        409: {"description": NO_BOUNDARY},
    },
)
async def get_map_svg(db: DbSession, session: CurrentSession) -> Response:
    """The sketch map (OSM layer + yard, mask outside the polygon, circle, numbered targets). For a player the
    `aria-label` has no address ("Kaart van je erf")."""
    for_player = session is not None and session.role is Role.PLAYER
    try:
        svg = await play_area_map.map_svg(db, for_player=for_player)
    except NoBoundaryError as exc:
        raise _no_boundary() from exc
    return Response(svg, media_type="image/svg+xml")


@router.get(
    "/playfield.json",
    response_model=Playfield,
    summary="Het speelveld als playfield.json",
    responses={409: {"description": NO_BOUNDARY}},
)
async def get_playfield(db: DbSession) -> Playfield:
    try:
        return await play_area_map.playfield(db)
    except NoBoundaryError as exc:
        raise _no_boundary() from exc
