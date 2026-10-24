---
name: docker-devops
description: "Werkt met de Dockerfiles en docker-compose.yml van dit project: services starten en debuggen, healthchecks en volumes, en images geschikt maken voor productie. Gebruik bij problemen met containers, wijzigingen in docker-compose.yml of het voorbereiden van een deployment."
---

# Docker-devops

## Wat er al staat

- `docker-compose.yml` in de projectroot, met de services die bij de gekozen stack horen.
- `Dockerfile.dev` in `backend/` en `frontend/`: ontwikkelimages met hot reload; de broncode is als volume gekoppeld. `docker-compose.yml` gebruikt deze.
- `Dockerfile` in `backend/` en `frontend/`: productie-images (de frontend is een multi-stage build: Node bouwt, nginx serveert `dist/` met `nginx.conf`). De backend draait migraties bij het starten als Alembic is ingericht, en schrijft blijvende bestanden alleen onder `/data`.
- De poorten komen uit de `.env` in de projectroot (`BACKEND_PORT`, `FRONTEND_PORT`, `POSTGRES_PORT`); zie `appcreator ports`.
- PostgreSQL heeft een healthcheck en een named volume (`postgres_data`). Het compose-project heet vast `questgame`, dus ook vanuit een git-worktree ontstaat geen tweede container.

Het wachtwoord `postgrespassword` in `docker-compose.yml` is alleen bedoeld voor lokale ontwikkeling.

## Dagelijks gebruik

```bash
# Services op de achtergrond starten
docker compose up -d

# Status en poorten
docker compose ps

# Logs van één service volgen
docker compose logs -f backend

# Opnieuw bouwen na een wijziging in requirements.txt of package.json
docker compose up -d --build backend

# Stoppen, data blijft bewaard
docker compose down
```

`docker compose down -v` verwijdert ook de volumes en daarmee de hele database. Voer dat alleen uit als de gebruiker daar om vraagt.

## Problemen opsporen

1. `docker compose ps`: draait de service, en is hij `healthy`?
2. `docker compose logs <service>`: wat is de laatste foutmelding?
3. Poort bezet (`port is already allocated`): kijk met `docker ps` en `lsof -i :<poort>` wie de poort gebruikt, of kies een nieuw poortblok met `appcreator ports --reassign` (dat werkt ook `DATABASE_URL` in `backend/.env` bij).
4. Backend kan de database niet bereiken: binnen Compose is de hostnaam `postgres`, buiten Compose `localhost`.

## Naar productie

De productie-images staan klaar (`Dockerfile`). Vraag waar de applicatie gaat draaien; voor de hobbyserver is er de skill `hobbyserver-deploy`. Controleer daarna:

- **Backend:** draaien als niet-root gebruiker als de hosting dat vraagt.
- **Geheimen:** wachtwoorden en sleutels komen uit de omgeving of een secrets-voorziening, niet uit `docker-compose.yml` of een gecommit `.env`-bestand.
- **Instellingen:** zet `DEBUG=False` en beperk `CORS_ORIGINS` tot het eigen domein (zie `docs/configuratie.md`).
- **Database:** gebruik migraties in plaats van `create_all`.

Zet productie-instellingen in een apart bestand, bijvoorbeeld `docker-compose.prod.yml`, zodat de ontwikkelomgeving blijft werken.
