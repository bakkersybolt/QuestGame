---
onderwerp: Metingen (#12)
categorie: onderdeel
trefwoorden: [metingen, tijdlijn, spelgebeurtenissen, game_events, sensor_minutes, energie, kruisdraad, echarts, metrics, resolutie, log binnen, nieuw venster]
code:
  - backend/app/services/game_events.py
  - backend/app/services/sensor_minutes.py
  - backend/app/api/v1/endpoints/metrics.py
  - backend/app/services/metrics.py
  - backend/app/schemas/metrics.py
  - backend/app/cli/rebuild_sensor_minutes.py
  - frontend/src/views/metrics/
  - frontend/src/components/metrics/
bijgewerkt: sprint-6b
---

# Metingen (#12)

## Wat het doet

De beheerder ziet op `/metingen` (alleen `admin`, lazy geladen) op één tijdas wat de communicator mat, wat de
backend ervan maakte en wat het kind merkte. Bovenaan staan de tegels **Nu**, daaronder de tijdlijn en de tab
**Instellingen** (zie [Spelinstellingen](spelinstellingen.md)). Op de spelerschermen opent de knop "Metingen in
nieuw venster" (`MetricsWindowButton.vue`, alleen voor `admin`) deze pagina naast het spel. Het ontwerp staat in
`.docs/ontwerp/09-metingen.md`.

## API

| Endpoint | Wat |
| :--- | :--- |
| `GET /api/v1/metrics/now` | De tegels: communicator, energie, open opdracht, batterijschatting, sensoren die niet in orde zijn |
| `GET /api/v1/metrics/timeline` | Banen Sensoren, Afgeleid en Spel voor een periode en resolutie (minuut, kwartier, uur, dag; zonder resolutie kiest `default_resolution` er een). Onbekende `device` geeft 404 |

Geen posities in de antwoorden (privacy): alleen de sleutels van de minuten en de numerieke telemetrie.

## Spelgebeurtenissen

Elke wijziging van energie, opdracht, bericht, onthulling, `device.mode` en elke reset schrijft een rij in
`game_events`, in dezelfde transactie als de wijziging (`record_game_event`). Na de commit gaat hij live als
`{"type": "game_event", ...}` op `/devices/stream` (`publish_pending_game_events`). Een rij wordt nooit gewijzigd.
Migratie `0009_metrics` zette de bestaande opdrachten, rondjes, berichten en onthullingen één keer om
(`detail.backfilled`); van `mode_changed` is geen historie.

## Minuutwaarden

`sensor_minutes` houdt per apparaat en minuut de sensorwaarden bij, zodat lange periodes snel laden
(`services/sensor_minutes.py`):

- Een minuut wordt altijd opnieuw opgebouwd uit de ruwe regels in `log_chunks`, nooit opgeteld. Dubbele stukken of
  een andere volgorde geven hetzelfde resultaat.
- `update_for_chunk` draait bij elk nieuw logstuk (`log_sync.store_chunk`); `refresh_session` als een sessie later
  kloktijd krijgt; `rescore` na nieuwe spelinstellingen (alleen `outdoor_score`).
- Per minuut: `activity` (seconden stil/lopen/rennen), `steps`, `values` per sleutel (`avg`, `min`, `max`),
  `outdoor_score` en het weer van dat uur. `outdoor_score` is null in een minuut zonder signaal.
- Alles opnieuw opbouwen: `python -m app.cli.rebuild_sensor_minutes [--device <id>]` (zie [Beheer](../beheer.md)).

## Tijdlijn in de frontend

- `MetricsView.vue` met `NowTiles.vue` en `MetricsTimeline.vue` (ECharts via `vue-echarts`, SVG-renderer, alleen
  de gebruikte onderdelen). Meerdere grids met een gekoppelde x-as en één kruisdraad.
- `useMetricsTimeline` laadt de periode en laadt opnieuw bij `outing`, `game_event` en `log_chunk` op
  `/devices/stream` (`useDeviceStream`).
- Per rondje twee stippellijnen: "log binnen" (`log_received_at`, het eerste logstuk na het einde) en
  "beoordeeld" (`evaluated_at`).
- Bij grove resoluties is de activiteit het gemiddelde aantal seconden per gemeten minuut.

## Testen en beperkingen

Backend `test_metrics.py`, `test_sensor_minutes.py`, `test_game_events.py`; e2e `frontend/e2e/metrics.spec.ts`;
snapshot `tools/snapshots/metrics.json`. Open todo's: drempellijnen volgen nog de standaardwaarden, en het weer
wordt binnen de open transactie opgehaald.

## Zie ook

[Spelinstellingen](spelinstellingen.md) · [Rondjes](rondjes.md) · [Logboek](logboek.md) · hulpartikel `beheer/metingen`
