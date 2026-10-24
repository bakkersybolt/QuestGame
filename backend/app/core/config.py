from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # The root .env holds the ports and the broker account (shared with Docker Compose); backend/.env wins
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "QuestGame"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    # Origins that may call the API from a browser (the Vite dev server by default)
    CORS_ORIGINS: list[str] = ["http://localhost:5300"]

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgrespassword@localhost:5434/questgame_db"

    @field_validator("DATABASE_URL")
    @classmethod
    def _use_asyncpg_driver(cls, value: str) -> str:
        """Accept a plain `postgresql://` URL (as a server provides) and use the asyncpg driver for it."""
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+asyncpg://" + value.removeprefix(prefix)
        return value

    # MQTT broker (Mosquitto) between the devices and the backend; see docs/onderdelen/koppeling.md
    MQTT_ENABLED: bool = True
    MQTT_HOST: str = "localhost"
    MQTT_PORT: int = 1885
    MQTT_TLS: bool = False
    MQTT_ADMIN_USER: str = "admin"
    MQTT_ADMIN_PASSWORD: str = ""
    # Address a device uses to reach the broker; empty in development (tools/ fill in the laptop's address)
    MQTT_PUBLIC_URI: str = ""
    TELEMETRY_KEEP_DAYS: int = 30
    # Log every SQL statement (very busy with devices); for debugging only
    SQL_ECHO: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
