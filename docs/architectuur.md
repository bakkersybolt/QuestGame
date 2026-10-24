---
onderwerp: Architectuur
categorie: architectuur
trefwoorden: [architectuur, opbouw, onderdelen, stack, mappen, backend, frontend, database]
code:
  - backend/app/
  - frontend/src/
bijgewerkt: start
---

# Architectuur

QuestGame bestaat uit een FastAPI-backend en een Vue 3-frontend met PostgreSQL. Het ontwerp en de reden voor keuzes staan in `.docs/ontwerp/`.

## Hoe het werkt

| Onderdeel | Techniek | Map |
| :--- | :--- | :--- |
| API | FastAPI, Pydantic v2, async SQLAlchemy 2.0 | `backend/app/` |
| Webapp | Vue 3, Vite, TypeScript, Tailwind, shadcn-vue | `frontend/src/` |
| Database | PostgreSQL 16 in Docker | `docker-compose.yml` |
| Hardware | ESP32, C++ met PlatformIO | `firmware/` |
| Broker | Mosquitto (MQTT) met dynamic security | `mosquitto/`, `docker-compose.yml` |
| Contract | Berichten en topics tussen firmware en backend | `contract/messages.json` |

1. Alle endpoints staan onder `/api/v1` (`backend/app/api/v1/router.py`); per onderwerp een bestand in `endpoints/`.
2. Modellen staan in `backend/app/models/`, schema's voor in- en uitvoer in `backend/app/schemas/`.
3. De frontend praat met de API via `src/services/api.ts`. In ontwikkeling stuurt de Vite-proxy `/api` door naar de backend, dus er is geen CORS nodig.
4. Types voor de API komen uit de OpenAPI-specificatie (`npm run generate:types` → `src/types/schema.d.ts`).

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Instellingen | `backend/app/core/config.py` |
| Databasesessie | `backend/app/db/session.py` |
| Afhankelijkheden voor endpoints | `backend/app/api/deps.py` |
| Koppeling met de broker | `backend/app/iot/` (zie [Koppeling met de hardware](onderdelen/koppeling.md)) |
| Routes van de webapp | `frontend/src/router/routes.ts` |
| Thema en design tokens | `frontend/src/assets/` |

## Zie ook

- [Lokaal ontwikkelen](lokaal-ontwikkelen.md)
- [Configuratie](configuratie.md)
