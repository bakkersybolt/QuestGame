from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Reserve Overpass server when the first one fails or is too slow
OVERPASS_FALLBACK_URL = "https://overpass.kumi.systems/api/interpreter"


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
    # The continuous log of the communicators (log_chunks); sessions and outings stay
    LOG_KEEP_DAYS: int = 30
    # Log every SQL statement (very busy with devices); for debugging only
    SQL_ECHO: bool = False

    # The one password of the app (no accounts). Empty = no login, allowed only with DEBUG on
    APP_PASSWORD: str = ""

    # Center of a play area without a boundary yet (the middle of the Netherlands)
    DEFAULT_CENTER_LAT: float = 52.1326
    DEFAULT_CENTER_LON: float = 5.2913

    # OpenStreetMap services: address search (Nominatim) and places in the play area (Overpass)
    NOMINATIM_URL: str = "https://nominatim.openstreetmap.org"
    OVERPASS_URL: str = "https://overpass-api.de/api/interpreter"
    # Overpass servers in order; empty = OVERPASS_URL first, then OVERPASS_FALLBACK_URL as a reserve
    OVERPASS_URLS: list[str] = []
    # Both services ask for an identifying User-Agent
    OSM_USER_AGENT: str = "QuestGame/0.1 (+https://aaronbakker.nl)"

    # PDOK Locatieserver: Dutch address search (first choice; Nominatim is the reserve)
    PDOK_LOCATIESERVER_URL: str = "https://api.pdok.nl/bzk/locatieserver/search/v3_1/free"

    # Play field (game map): default circle radius and the most targets in a proposal
    PLAYFIELD_DEFAULT_RADIUS_M: float = 50
    PLAYFIELD_MAX_TARGETS: int = 20

    # Outings (rondjes, sprint 6): an outing is closed after this many indoor minutes in a row
    OUTING_CLOSE_INDOOR_MINUTES: int = 5
    # Weather for the outdoor score (temperature and humidity per hour); replaced in the tests
    OPEN_METEO_URL: str = "https://api.open-meteo.com/v1/forecast"

    # Test only, and only with DEBUG on: answer PDOK, Nominatim and Overpass from JSON files in this directory
    EXTERNAL_FIXTURES_DIR: str = ""

    @model_validator(mode="after")
    def _default_overpass_urls(self) -> "Settings":
        if not self.OVERPASS_URLS:
            self.OVERPASS_URLS = [self.OVERPASS_URL, OVERPASS_FALLBACK_URL]
        return self

    @property
    def auth_enabled(self) -> bool:
        """Login is required as soon as a password is set."""
        return bool(self.APP_PASSWORD)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
