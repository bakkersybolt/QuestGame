import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.migrations import run_migrations
from app.db.session import async_session_maker, engine
from app.iot.service import iot_service
from app.services.play_area_setup import check_auth_settings, ensure_play_area
from app.services.player_setup import ensure_player
from app.testmode.communicator import test_communicator

# Messages of the app itself (broker connection, devices) next to the uvicorn logs
logging.basicConfig(format="%(levelname)-9s %(name)s: %(message)s")
logging.getLogger("app").setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup logica: no password outside development = refuse to start
    check_auth_settings()
    # Alembic instead of create_all: it also adds columns to existing tables (app/db/migrations.py)
    await run_migrations()
    async with async_session_maker() as session:
        await ensure_play_area(session)
        await ensure_player(session)
    # Connection to the MQTT broker (devices); reconnects by itself, the app also starts without broker
    if settings.MQTT_ENABLED:
        await iot_service.start()
    yield
    # Shutdown logica
    await test_communicator.disconnect()
    await iot_service.stop()
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Ready Backend gegenereerd via AppCreator CLI",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS Middleware configuratie
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Koppel API v1 routes
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/", summary="Root Index")
async def root():
    return {
        "message": f"Welkom bij {settings.APP_NAME} API!",
        "docs": "/docs",
        "health": f"{settings.API_V1_STR}/health",
    }
