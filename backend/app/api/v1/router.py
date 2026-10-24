from fastapi import APIRouter

from app.api.v1.endpoints import (
    devices,
    health,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(devices.router, prefix="/devices", tags=["Devices"])
api_router.include_router(devices.contract_router, prefix="/contract", tags=["Devices"])
