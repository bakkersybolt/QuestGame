---
aangemaakt: 2026-11-14
bron: agent
prioriteit: laag
bestanden:
  - backend/app/services/game_settings.py
  - frontend/src/components/metrics/settings/SettingsVersions.vue
---

# Terugzetten van spelinstellingen herberekent niets

## Wat

`POST /settings/game/versions/{version}/restore` maakt een nieuwe actieve versie, maar berekent bestaande rondjes en `sensor_minutes` niet opnieuw. Er is geen keuze "Ook alle bestaande rondjes" zoals bij Opslaan.

## Waarom

Punt 4 uit "Nog open voor fase 3" van sprint 6b. Het gedrag is in lijn met "Alleen nieuwe rondjes" en is bewust zo gelaten; wel kan de beheerder verwachten dat terugzetten ook de oude uitkomsten terugzet.

## Aanpak

- Een parameter `recalculate` op restore (net als `GameSettingsUpdate`), met `recalculate_all` na de commit;
- in `SettingsVersions` dezelfde keuze tonen als bij Opslaan. Eerst met de gebruiker afstemmen of dat gewenst is.
