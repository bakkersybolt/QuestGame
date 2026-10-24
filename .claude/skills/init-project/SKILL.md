---
name: init-project
description: "Startpunt voor een nieuw gegenereerd project: controleert de ontwikkelomgeving en start daarna de ontwerpsessie of de intake. Gebruik direct na het genereren van het project, of wanneer de gebruiker /init-project typt of vraagt om het project op te starten."
---

# Init-project

Doorloop de stappen in volgorde.

## Stap 1: Omgeving controleren

1. Lees `CLAUDE.md` en `.appcreator.json` voor de gekozen stack.
2. Controleer de onderdelen hieronder en meld per onderdeel in één regel of het in orde is.
   - **Backend:** bestaat `backend/.venv`? Zo niet: `cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
   - **Frontend:** bestaat `frontend/node_modules`? Zo niet: `cd frontend && npm install`.
   - **Database:** is Docker beschikbaar (`docker --version`)? PostgreSQL draait in een container.
   - **PlatformIO:** werkt `pio --version` (of `~/.platformio/penv/bin/pio --version`)? Zo niet: verwijs naar de installatie-instructies van PlatformIO (`pip install platformio` of de VS Code-extensie PlatformIO IDE).
   - **Build:** slaagt `cd firmware && pio run -e dev`? De eerste keer downloadt PlatformIO het ESP32-platform; dat duurt een paar minuten.
   - **Broker:** is Docker beschikbaar? Mosquitto draait in een container (`docker compose up -d mosquitto`). Staat `MQTT_ADMIN_PASSWORD` in `.env`?
   - **Koppeling:** slagen `cd backend && .venv/bin/pytest tests/test_contract.py` en `cd firmware && pio test -e native`?
   - **Git:** is er een repository (`git status`)?
3. Vraag toestemming voordat je iets installeert.
4. Meld dat het project lokaal start met `appcreator dev` (of `./dev.sh`).
5. Leg de gebruiker kort uit hoe de hardware meedoet: `appcreator flash` zet de firmware op de ESP32, `backend/.venv/bin/python tools/provision_device.py --name "<naam>"` stelt hem in, en zonder hardware werkt `backend/.venv/bin/python tools/simulate_device.py`. `appcreator dev` toont dan de logs van de apparaten.

## Stap 2: Door naar de ontwerpsessie

Stel hier geen vragen over het doel van de applicatie: dat is de eerste ronde van de ontwerpsessie.

Ga direct door met de skill `brainstorm-architect` (`.claude/skills/brainstorm-architect/SKILL.md`). Die diept in rondes het doel, de gebruikers, de hardware en de koppeling, het datamodel, de API en de schermen uit en legt het ontwerp vast in `.docs/ontwerp/` (één bestand per onderdeel) en de bouwvolgorde in `.docs/sprints/overzicht.md`. Bouw geen functies voordat dat ontwerp er is; daarna gaat het bouwen per sprint met `/sprint-plan`.
