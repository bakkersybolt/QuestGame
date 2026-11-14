---
onderwerp: Architectuur
categorie: architectuur
trefwoorden: [architectuur, opbouw, onderdelen, stack, mappen, backend, frontend, database, services, openstreetmap, pdok, game-map, alembic, inloggen, esp32, firebeetle, ota, live, rollen, speler, beheerder, onboarding, controlescherm, stem, kompas, logboek, rondjes, buiten-score, open-meteo, energie, eerste contact]
code:
  - backend/app/
  - frontend/src/
bijgewerkt: sprint-6b
---

# Architectuur

QuestGame bestaat uit een FastAPI-backend en een Vue 3-frontend met PostgreSQL. Het ontwerp en de reden voor keuzes staan in `.docs/ontwerp/`.

## Hoe het werkt

| Onderdeel | Techniek | Map |
| :--- | :--- | :--- |
| API | FastAPI, Pydantic v2, async SQLAlchemy 2.0 | `backend/app/` |
| Webapp | Vue 3, Vite, TypeScript, Tailwind, shadcn-vue | `frontend/src/` |
| Database | PostgreSQL 16 in Docker | `docker-compose.yml` |
| Hardware | ESP32-S3 (DFRobot FireBeetle 2), C++ met PlatformIO; bijwerken via wifi (OTA) met rollback | `firmware/` |
| Broker | Mosquitto (MQTT) met dynamic security | `mosquitto/`, `docker-compose.yml` |
| Contract | Berichten en topics tussen firmware en backend | `contract/messages.json` |
| Kaart en doelen | Leaflet met Geoman in de browser, met PDOK-luchtfoto en OSM-tegels; adres zoeken via PDOK (reserve Nominatim) en Overpass via de backend | `frontend/src/components/play-area/`, `backend/app/services/` |
| Game-map | Eigen kaartmotor (SVG en `playfield.json`) | `backend/app/services/playfield/` |
| Weer | Open-Meteo per uur (temperatuur, vocht) voor de buiten-score; alleen het afgeronde middelpunt van het speelveld | `backend/app/services/weather.py` |
| Stem van de communicator | WAV's gemaakt met `tools/make_phrases.py`, op LittleFS | `firmware/data/phrases/` |

1. Alle endpoints staan onder `/api/v1` (`backend/app/api/v1/router.py`); per onderwerp een bestand in `endpoints/`.
2. Modellen staan in `backend/app/models/`, schema's voor in- en uitvoer in `backend/app/schemas/`. De regels zitten in `backend/app/services/`; de endpoints zijn dun en zetten de fouten van een service om naar een statuscode.
3. Alles behalve `/health` en `/auth/*` vraagt een sessiecookie met een rol (zie [Inloggen en sessies](onderdelen/inloggen.md)): de **beheerder** (ouder, wachtwoord) ziet de beheerschermen, de **speler** (kind, code van de communicator) alleen #10 Verbinden, #2 Controlescherm en #11 Kaart (zie [Onboarding](onderdelen/onboarding.md)). Bij het opstarten (lifespan in `backend/app/main.py`) controleert de backend die instelling, voert hij de Alembic-migraties uit (`backend/app/db/migrations.py`) en zorgt hij dat er één speelveld en één speler is.
4. De frontend praat met de API via `src/services/api.ts`, met het cookie (`withCredentials`). In ontwikkeling stuurt de Vite-proxy `/api` door naar de backend, dus er is geen CORS nodig.
5. Het spel draait op metingen: de communicator logt continu en stuurt zijn log na thuiskomst in stukken via de broker. De backend knipt daar rondjes buiten uit, beoordeelt de open opdracht en verhoogt de energie; #2 krijgt een seintje over `/console/stream`, #6 en #7 over `/devices/stream`. Elke spelwijziging komt ook in `game_events` en de sensorwaarden per minuut in `sensor_minutes`; daaruit toont #12 Metingen één tijdlijn (zie [Metingen](onderdelen/metingen.md)). De rekenregels zijn [spelinstellingen](onderdelen/spelinstellingen.md) in versies.
6. Types voor de API komen uit de OpenAPI-specificatie (`npm run generate:types` → `src/types/schema.d.ts`).

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Instellingen | `backend/app/core/config.py` |
| Databasesessie | `backend/app/db/session.py` |
| Afhankelijkheden voor endpoints | `backend/app/api/deps.py` |
| Koppeling met de broker | `backend/app/iot/` (zie [Koppeling met de hardware](onderdelen/koppeling.md)) |
| Apparaten in de webapp (tabs Overzicht en Live) | `frontend/src/views/devices/`, `frontend/src/components/devices/` |
| Firmware | `firmware/src/` (zie [Firmware](onderdelen/firmware.md)) |
| Routes van de webapp | `frontend/src/router/routes.ts` |
| Inloggen en rollen | `backend/app/core/security.py`, `backend/app/api/deps.py`, `frontend/src/router/guard.ts` (zie [Inloggen en sessies](onderdelen/inloggen.md)) |
| Speler, controlescherm en spelerkaart | `backend/app/services/{onboarding,player,console,player_map}.py`, `frontend/src/views/player/` (zie [Onboarding](onderdelen/onboarding.md)) |
| Kop en stem van de communicator | `firmware/src/head.*`, `firmware/src/voice.*` (zie [Stem](onderdelen/stem.md)) |
| Kompas op de led-ring en testopdracht | `backend/app/services/compass.py`, `firmware/src/compass.*`, `firmware/lib/compass/` (zie [Kompas](onderdelen/kompas.md)) |
| Continu log van de communicator (stukken ontvangen en bevestigen) | `backend/app/services/log_sync.py`, `firmware/src/log_store.*`, `firmware/src/log_sync.*` (zie [Logboek](onderdelen/logboek.md)) |
| Rondjes knippen, buiten-score, #6 en #7 | `backend/app/services/{outings,outdoor_score,weather}.py`, `frontend/src/views/outings/` (zie [Rondjes](onderdelen/rondjes.md)) |
| Beoordelen, energie, eerste contact en reeks | `backend/app/services/{evaluation,first_contact,quest_catalog}.py` (zie [Onboarding](onderdelen/onboarding.md)) |
| Speelveld, doelen en erf | `backend/app/services/play_area.py`, `yard_features.py` (zie [Speelveld en plekken](onderdelen/speelveld.md)) |
| Game-map en `playfield.json` | `backend/app/services/playfield/`, `play_area_map.py` (zie [De game-map](onderdelen/game-map.md)) |
| Migraties | `backend/alembic/` (zie [Beheer](beheer.md)) |
| Thema, design tokens en menu | `frontend/src/assets/`, `frontend/src/components/layout/` (zie [Uitstraling en navigatie](onderdelen/uitstraling-en-navigatie.md)) |

## Zie ook

- [Lokaal ontwikkelen](lokaal-ontwikkelen.md)
- [Configuratie](configuratie.md)
- Ontwerp en besluiten: `.docs/ontwerp/README.md`
