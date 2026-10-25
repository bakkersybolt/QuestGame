from fastapi import APIRouter, Depends

from app.api.deps import require_auth
from app.api.v1.endpoints import (
    auth,
    devices,
    health,
    play_area,
    play_area_map,
    yard_features,
)

# Everything except /health and /auth/* needs the session cookie (when APP_PASSWORD is set).
# The WebSocket /devices/stream checks the cookie itself (HTTP dependencies do not answer a handshake).
protected = [Depends(require_auth)]

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(devices.router, prefix="/devices", tags=["Devices"], dependencies=protected)
api_router.include_router(
    devices.contract_router, prefix="/contract", tags=["Devices"], dependencies=protected
)
api_router.include_router(play_area.router, prefix="/play-area", tags=["Play area"], dependencies=protected)
api_router.include_router(
    play_area_map.router, prefix="/play-area", tags=["Play area"], dependencies=protected
)
api_router.include_router(
    yard_features.router, prefix="/play-area/yard-features", tags=["Play area"], dependencies=protected
)
