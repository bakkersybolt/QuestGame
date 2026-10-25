---
aangemaakt: 2026-10-25
bron: gebruiker
prioriteit: middel
bestanden:
  - .claude/skills/sprint-plan/SKILL.md
---

# Bij het afsluiten de backend opstarten tegen een kopie van de eigen database

## Wat

Voeg aan mode 4, stap 4 ("Close the sprint") van de skill `sprint-plan` een controle toe: de leider maakt een
kopie van de ontwikkeldatabase van de gebruiker (`createdb -T questgame_db questgame_startcheck_test`), start
de backend van de sprintbranch daartegen op een agentpoort (8201–8209, `MQTT_ENABLED=false`), controleert dat
het opstarten slaagt (migraties) en dat `GET /api/v1/play-area` antwoordt, en ruimt de kopie daarna op.
Voeg daarnaast in de werkafspraken toe: tijdens een sequentiële fase in de hoofdmap draait `appcreator dev`
daar niet mee.

## Waarom

Na sprint 2 startte de backend van de gebruiker niet meer: `relation "yard_features" already exists`. Tijdens
fase 1 had de draaiende backend (`--reload`) met een tussenversie van de code `create_all` gedaan, waardoor de
nieuwe tabel al bestond zonder de nieuwe kolommen. De tests (SQLite, lege testdatabases) zagen dat niet; een
start tegen de echte database wel.

## Aanpak

1. Stap toevoegen aan mode 4, stap 4, vóór het mergen naar `main`.
2. Faalt de start, dan eerst oplossen (migratie robuuster maken of met de gebruiker afstemmen) en pas daarna mergen.
