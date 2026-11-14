---
onderwerp: Spelinstellingen
categorie: onderdeel
trefwoorden: [spelinstellingen, game_settings, versies, proefberekening, herberekenen, buiten-score, drempels, settings_version, terugzetten, alleen nieuwe rondjes]
code:
  - backend/app/services/game_settings_defs.py
  - backend/app/services/game_settings.py
  - backend/app/api/v1/endpoints/game_settings.py
  - backend/app/schemas/game_settings.py
  - backend/app/models/game_settings.py
  - frontend/src/components/metrics/settings/
bijgewerkt: sprint-6b
---

# Spelinstellingen

## Wat het doet

De regels die bepalen wat een meting betekent (buiten-score, rondjes, renstukken, energie) zijn spelinstellingen.
De 22 definities (standaard, bereik, stap, eenheid, uitleg), in de groepen `outdoor_score`, `outings`, `runs` en
`energy`, staan in `backend/app/services/game_settings_defs.py`; de gekozen waarden in `game_settings`, in
versies. Zonder rij gelden de standaarden (versie 0). De beheerder past ze aan in de tab **Instellingen** van
[#12 Metingen](metingen.md).

## Regels

- Precies één versie is actief; een versie wordt nooit gewijzigd of verwijderd. Opslaan neemt een transactielock.
- `active_settings(db)` geeft de actieve versie en haar waarden. De berekeningen (`outdoor_score`, `outings`,
  `evaluation`, `first_contact`, `onboarding`, `log_sync`) krijgen die als `GameSettingsValues` mee; de
  standaarden zijn precies de vaste waarden van sprint 6.
- Elk rondje onthoudt met welke versie het is berekend (`outing_results.settings_version`).
- Herberekenen verandert nooit de energie of de opdrachten.

## API (alleen `admin`)

| Endpoint | Wat |
| :--- | :--- |
| `GET /api/v1/settings/game` | Actieve versie met alle definities en waarden |
| `GET /api/v1/settings/game/versions` | Alle versies |
| `POST /api/v1/settings/game/preview` | Proefberekening per rondje (oud en nieuw); slaat niets op, altijd een rollback |
| `PUT /api/v1/settings/game` | Nieuwe actieve versie. `recalculate: "none"` (Alleen nieuwe rondjes) of `"all"`: elk gesloten rondje opnieuw beoordelen en daarna `sensor_minutes.rescore`. Rondjes die nog `receiving` zijn worden overgeslagen en geteld |
| `POST /api/v1/settings/game/versions/{version}/restore` | Een oude versie opnieuw actief maken; herberekent niets |

Een waarde buiten het bereik of een onbekende sleutel geeft 422 met `loc = ["body", "values", <sleutel>]`.

## Frontend

`GameSettingsPanel.vue` (met `PreviewTable.vue` en `SettingsVersions.vue`) en `useGameSettings`. Een
proefberekening gaat via `emit('preview', ...)` naar de tijdlijn.

## Testen

`tests/test_game_settings.py`, `test_game_settings_defs.py`, `test_contract_game_settings.py`;
`GameSettingsPanel.spec.ts`, `useGameSettings.spec.ts`; API-snapshot `tools/snapshots/game_settings.json`.

## Zie ook

[Metingen](metingen.md) · [Rondjes](rondjes.md) · hulpartikel `beheer/metingen`
