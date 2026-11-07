---
onderwerp: Lokaal ontwikkelen
categorie: ontwikkelen
trefwoorden: [installeren, starten, poorten, docker, venv, worktree, types genereren, proxy, appcreator dev, inloggen, wachtwoord, lokaal netwerk, ota, usb-logs, speler, beheerder, simulator]
code:
  - dev.sh
  - docker-compose.yml
  - .env
bijgewerkt: sprint-5
---

# Lokaal ontwikkelen

## Poorten

Deze app heeft een eigen poortblok, zodat hij naast andere apps en worktrees draait. De waarden staan in `.env` in de projectroot; `appcreator ports` toont ze en `appcreator ports --reassign` kiest een nieuw blok.

<!-- appcreator:ports:start -->
| Wat | Poort |
| :--- | :--- |
| Frontend (Vite) | 5300 |
| Backend | 8200 |
| PostgreSQL (`questgame-postgres`) | 5434 |
| MQTT-broker (`questgame-mosquitto`) | 1885 |
| Testbackends van agents | 8201–8209 |
| End-to-end (backend / frontend) | 8210 / 5310 |
<!-- appcreator:ports:end -->

## Installeren

1. `cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
2. `cd frontend && npm install`
3. Git-hooks eenmalig per kloon: `git config core.hooksPath .githooks`.

## Starten

1. Alles samen met gecombineerde logs: `appcreator dev` (of `./dev.sh`, maar die leest de USB-poort van een controller niet mee). Dat start eerst de database met `docker compose up -d postgres`; het compose-project heet vast `questgame`, dus ook vanuit een worktree ontstaat geen tweede container.
2. Los: `cd backend && .venv/bin/uvicorn app.main:app --reload --port 8200` en `cd frontend && npm run dev`.
3. API-documentatie: http://localhost:8200/docs.
4. De Vite-proxy stuurt `/api` (ook WebSockets) door; een andere backend kies je met `VITE_PROXY_TARGET`.
5. Inloggen: met `APP_PASSWORD` in `backend/.env` vraagt de app om dat wachtwoord; laat je het leeg (met `DEBUG=true`), dan staat inloggen uit (zonder cookie ben je beheerder). Zie [Inloggen en sessies](onderdelen/inloggen.md).

## Types genereren

Met de backend aan: `cd frontend && npm run generate:types`. Queryparameters staan per operatie (`operations["…"]["parameters"]["query"]`), niet bij het pad.

## Hardware

1. PlatformIO is nodig voor de firmware (`pip install platformio` of de VS Code-extensie); `appcreator flash` vindt het ook in `~/.platformio`.
2. `appcreator dev` start ook de broker en toont de logs van apparaten (`[<device_id>]`), de USB-uitvoer (`[esp32]`) en kondigt de broker aan via mDNS.
3. Eerste keer per apparaat: `appcreator flash`, daarna `backend/.venv/bin/python tools/provision_device.py --name "<naam>"`. De ESP32 en je laptop moeten op hetzelfde (2,4 GHz) wifi-netwerk zitten.
4. Zonder hardware: `backend/.venv/bin/python tools/simulate_device.py`.
5. macOS vraagt de eerste keer of Docker inkomende verbindingen mag ontvangen: kies **Toestaan**, anders bereikt de ESP32 de broker niet.
6. Bijwerken via wifi (`appcreator flash --env ota`) vraagt in macOS toestemming voor **Lokaal netwerk** voor je terminal of editor (Systeeminstellingen → Privacy en beveiliging). Zie [Beheer](beheer.md#firmware-bijwerken-via-ota).

## Werken in een worktree

1. `git worktree add ../questgame-<onderwerp> -b <type>/<onderwerp> main`
2. Link de afhankelijkheden: `ln -s <hoofdmap>/backend/.venv backend/.venv` en `ln -s <hoofdmap>/frontend/node_modules frontend/node_modules`; kopieer `.env` en `backend/.env`.
3. Start de backend op een poort uit het agentblok (8201+) en wijs de frontend ernaar met `VITE_PROXY_TARGET=http://localhost:<poort>`.

## Zie ook

- [Configuratie](configuratie.md)
- [Testen](testen.md)
