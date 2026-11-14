from fastapi import APIRouter, Depends

from app.api.deps import require_admin, require_auth
from app.api.v1.endpoints import (
    auth,
    console,
    devices,
    game_settings,
    health,
    metrics,
    outings,
    play_area,
    play_area_map,
    player,
    player_map,
    test_mode,
    yard_features,
)
from app.core.config import settings

# Everything except /health and /auth/* needs the session cookie (when APP_PASSWORD is set).
# Admin routes: a player cookie gives 403. Player routes (console, map, player): the player and the admin;
# their endpoints get the player id through `PlayerId`. WebSockets check the cookie themselves (HTTP
# dependencies do not answer a handshake): /devices/stream admin only, /console/stream player or admin.
admin = [Depends(require_admin)]
player_or_admin = [Depends(require_auth)]

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(devices.router, prefix="/devices", tags=["Devices"], dependencies=admin)
api_router.include_router(devices.contract_router, prefix="/contract", tags=["Devices"], dependencies=admin)
api_router.include_router(outings.router, prefix="/outings", tags=["Outings"], dependencies=admin)
api_router.include_router(metrics.router, prefix="/metrics", tags=["Metrics"], dependencies=admin)
api_router.include_router(
    game_settings.router, prefix="/settings/game", tags=["Game settings"], dependencies=admin
)
api_router.include_router(play_area.router, prefix="/play-area", tags=["Play area"], dependencies=admin)
api_router.include_router(
    play_area_map.player_router, prefix="/play-area", tags=["Play area"], dependencies=player_or_admin
)
api_router.include_router(play_area_map.router, prefix="/play-area", tags=["Play area"], dependencies=admin)
api_router.include_router(
    yard_features.router, prefix="/play-area/yard-features", tags=["Play area"], dependencies=admin
)
api_router.include_router(player.router, prefix="/player", tags=["Player"], dependencies=player_or_admin)
api_router.include_router(console.router, tags=["Console"], dependencies=player_or_admin)
api_router.include_router(
    player_map.router, prefix="/player-map", tags=["Player"], dependencies=player_or_admin
)
# Test mode (a simulated communicator, see app/testmode/): only in development, never in production
if settings.DEBUG:
    api_router.include_router(test_mode.router, prefix="/test-mode", tags=["Test mode"], dependencies=admin)
