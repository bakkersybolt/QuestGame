---
onderwerp: Spelinstellingen
categorie: onderdeel
trefwoorden: [spelinstellingen, game_settings, versies, proefberekening, herberekenen, buiten-score, drempels, settings_version]
code:
  - backend/app/services/game_settings_defs.py
  - backend/app/api/v1/endpoints/game_settings.py
  - backend/app/schemas/game_settings.py
  - backend/app/models/game_settings.py
bijgewerkt: sprint-6b
---

# Spelinstellingen

Concept (sprint 6b, fundament); de documentatie-agent werkt dit bij aan het eind van de sprint.

## Wat het doet

De regels die bepalen wat een meting betekent (buiten-score, rondjes, renstukken, energie) zijn spelinstellingen.
De definities (standaard, bereik, eenheid, uitleg) staan in `backend/app/services/game_settings_defs.py`; de
gekozen waarden in `game_settings`, in versies. Zonder rij gelden de standaarden (versie 0).

## Regels

- Precies één versie is actief; een versie wordt nooit gewijzigd of verwijderd.
- `active_settings(db)` geeft de actieve versie en haar waarden. De berekeningen krijgen die als
  `GameSettingsValues` mee; de standaarden zijn precies de vaste waarden van sprint 6.
- Elk rondje onthoudt met welke versie het is berekend (`outing_results.settings_version`).
- Herberekenen verandert nooit de energie of de opdrachten.
