---
onderwerp: Configuratie
categorie: configuratie
trefwoorden: [configuratie, ota, OTA_PASSWORD, OTA_HOST, rollback, instellingen, omgevingsvariabelen, env, .env, settings, geheim, poort, cors, database, wachtwoord, APP_PASSWORD, TEST_DATABASE_URL, littlefs, FIRMWARE_VERSION, nominatim, overpass, middelpunt, LOG_KEEP_DAYS, OPEN_METEO_URL, rondjes]
code:
  - backend/app/core/config.py
  - .env
  - firmware/platformio.ini
  - frontend/.env
bijgewerkt: sprint-6
---

# Configuratie

Elke instelling uit `backend/app/core/config.py` staat hieronder; `backend/tests/test_docs.py` controleert dat. Waarden komen uit de omgeving of uit `backend/.env`.

## Backend (`backend/.env`)

| Variabele | Verplicht | Standaard | Waarvoor | Geheim |
| :--- | :--- | :--- | :--- | :--- |
| `APP_NAME` | nee | `QuestGame` | Naam in de API-documentatie | nee |
| `API_V1_STR` | nee | `/api/v1` | Voorvoegsel van alle routes | nee |
| `ENVIRONMENT` | nee | `development` | `development` of `production` | nee |
| `DEBUG` | nee | `True` | Extra foutinformatie; uit in productie | nee |
| `CORS_ORIGINS` | nee | `["http://localhost:5300"]` | Origins die de API vanuit een browser mogen aanroepen (JSON-lijst) | nee |
| `DATABASE_URL` | ja | `postgresql+asyncpg://…@localhost:5434/questgame_db` | Verbinding met de database | ja (wachtwoord) |
| `MQTT_ENABLED` | nee | `True` | Verbinden met de broker bij het starten (uit in de tests) | nee |
| `MQTT_HOST` | nee | `localhost` | Adres van de broker voor de backend (`mosquitto` in Docker) | nee |
| `MQTT_PORT` | nee | `1885` | Poort van de broker; lokaal uit `.env` in de projectroot | nee |
| `MQTT_TLS` | nee | `False` | TLS naar de broker (niet nodig binnen het Docker-netwerk) | nee |
| `MQTT_ADMIN_USER` | nee | `admin` | Beheeraccount van de backend op de broker | nee |
| `MQTT_ADMIN_PASSWORD` | ja | uit `.env` | Wachtwoord van dat account; lokaal willekeurig aangemaakt | ja |
| `MQTT_PUBLIC_URI` | nee | leeg | Brokeradres dat een apparaat krijgt (productie: `wss://<domein>/mqtt`) | nee |
| `TELEMETRY_KEEP_DAYS` | nee | `30` | Hoe lang metingen bewaard blijven | nee |
| `LOG_KEEP_DAYS` | nee | `30` | Hoe lang de logstukken van de communicators (`log_chunks`) bewaard blijven; sessies en rondjes blijven | nee |
| `OUTING_CLOSE_INDOOR_MINUTES` | nee | `5` | Na zoveel binnenminuten op rij is een rondje afgesloten | nee |
| `OPEN_METEO_URL` | nee | `https://api.open-meteo.com/v1/forecast` | Weer per uur (temperatuur, vocht) voor de buiten-score; alleen het middelpunt van het speelveld, afgerond op 2 decimalen | nee |
| `SQL_ECHO` | nee | `False` | Elke SQL-opdracht loggen; alleen om te debuggen | nee |
| `APP_PASSWORD` | ja (productie) | leeg | Het ene wachtwoord van de app. Leeg = geen inloggen, alleen toegestaan met `DEBUG` aan; anders start de backend niet. Productie: via het GitHub-secret `APP_SECRETS` | ja |
| `DEFAULT_CENTER_LAT`, `DEFAULT_CENTER_LON` | nee | `52.1326`, `5.2913` | Middelpunt van de kaart zolang het speelveld geen grens heeft (midden van Nederland) | nee |
| `NOMINATIM_URL` | nee | `https://nominatim.openstreetmap.org` | Adres zoeken (OpenStreetMap) | nee |
| `OVERPASS_URL` | nee | `https://overpass-api.de/api/interpreter` | Plekken ophalen uit OpenStreetMap | nee |
| `OVERPASS_URLS` | nee | leeg = `OVERPASS_URL`, dan `https://overpass.kumi.systems/api/interpreter` | Overpass-servers op volgorde; de volgende is de reserve als de vorige faalt (JSON-lijst) | nee |
| `PDOK_LOCATIESERVER_URL` | nee | `https://api.pdok.nl/bzk/locatieserver/search/v3_1/free` | Adres zoeken via PDOK (eerste keus, Nominatim is de reserve) | nee |
| `PLAYFIELD_DEFAULT_RADIUS_M` | nee | `50` | Standaardstraal van de cirkel rond de basis (m) | nee |
| `PLAYFIELD_MAX_TARGETS` | nee | `20` | Hoeveel doelen een voorstel hooguit bevat | nee |
| `EXTERNAL_FIXTURES_DIR` | nee | leeg | Alleen voor tests en alleen met `DEBUG` aan: PDOK, Nominatim en Overpass worden beantwoord uit JSON-bestanden in deze map (e2e) | nee |
| `OSM_USER_AGENT` | nee | `QuestGame/0.1 (+https://aaronbakker.nl)` | `User-Agent` naar Nominatim en Overpass | nee |
| `TEST_DATABASE_URL` | nee | leeg | Alleen voor `tests/test_migrations.py`: een lege Postgres-database met "test" in de naam (wordt leeggemaakt). Uit de omgeving of uit `backend/.env`; zonder deze waarde slaan de Postgres-migratietests over | ja (wachtwoord) |

## Poorten (`.env` in de projectroot)

Gelezen door Docker Compose, `dev.sh`, `appcreator dev` en Vite. Zie [Lokaal ontwikkelen](lokaal-ontwikkelen.md#poorten).

| Variabele | Waarvoor |
| :--- | :--- |
| `BACKEND_PORT` | Poort van de backend |
| `FRONTEND_PORT` | Poort van de Vite-devserver |
| `POSTGRES_PORT` | Hostpoort van de databasecontainer |
| `MQTT_PORT` | Poort van de broker (Mosquitto), op alle netwerkkaarten zodat een ESP32 hem bereikt |
| `MQTT_ADMIN_USER`, `MQTT_ADMIN_PASSWORD` | Beheeraccount van de broker; de backend en `appcreator dev` gebruiken het. Geheim |
| `AGENT_PORT_START` | Eerste poort voor testbackends van agents |
| `E2E_BACKEND_PORT`, `E2E_FRONTEND_PORT` | Poorten voor end-to-end-tests |
| `OTA_PASSWORD` | Wachtwoord voor bijwerken via wifi: hooguit 64 tekens, liefst alleen letters en cijfers. `provision_device.py` zet het ook in de NVS van de controller; leeg = OTA staat uit op dat apparaat. Geheim, niet in git |
| `OTA_HOST` | Doel van `pio run -e ota -t upload`: `<device_id>.local` of een IP-adres (`provision_device.py` print de regel). Verplicht bij een OTA-upload; `--upload-port`/`--port` gaat voor. Een shellvariabele gaat voor de `.env` |

## Firmware (`firmware/platformio.ini`)

| Instelling | Waarvoor |
| :--- | :--- |
| `BLE_PROVISIONING` | `1` = instellen via BLE (met NimBLE in `lib_deps`) |
| `TELEMETRY_INTERVAL_MS` | Tijd tussen metingen |
| `MQTT_DISCOVERY` | `1` in `env:dev`: broker zoeken via mDNS |
| `REMOTE_LOG_LEVEL` | Laagste logniveau via MQTT: 0 debug … 3 error |
| `FIRMWARE_VERSION` | Versie die de controller in `info` meldt; verhoog hem bij elke nieuwe versie |
| `[env:ota]` | Als `dev`, maar uploadt via wifi (espota); leest `OTA_HOST` en `OTA_PASSWORD` met `scripts/ota_env.py` |
| `board_build.filesystem` | `littlefs`: de datapartitie (`spiffs` in `partitions_16MB.csv`) bevat LittleFS met de bestanden uit `firmware/data/` (de zinnen van de stem) en het continue log. `pio run -t uploadfs` wist de hele partitie, ook het log: alleen na "Log: alles bevestigd" |
| `BOOT_GUARD_SELFTEST_FAIL` | Alleen om te testen: `1` keurt een nieuwe versie nooit goed, zodat de rollback volgt. Niet in `platformio.ini` zetten, maar per build: `PLATFORMIO_BUILD_FLAGS="-D BOOT_GUARD_SELFTEST_FAIL=1" pio run -e ota -t upload` |

De assen van het kompas (`MAG_AXES`) en de richting van de led-ring (`RING_CLOCKWISE`, `RING_LED0_DEG`) staan als constanten in `firmware/src/pins.h`, niet in `platformio.ini`: zie [Kompas](onderdelen/kompas.md).

Wifi, broker en account staan niet hier maar in de flash van het apparaat (zie [Firmware](onderdelen/firmware.md)).

## Frontend (`frontend/.env`)

| Variabele | Standaard | Waarvoor |
| :--- | :--- | :--- |
| `VITE_PROXY_TARGET` | `http://localhost:<BACKEND_PORT>` | Backend waar de dev-proxy `/api` naartoe stuurt |
| `VITE_API_URL` | `/api/v1` | Alleen zetten als de API op een ander domein staat |
| `VITE_APP_VERSION` | `0.1.0` | Versie die de app toont |
