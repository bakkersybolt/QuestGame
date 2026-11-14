---
onderwerp: Metingen (#12)
categorie: onderdeel
trefwoorden: [metingen, tijdlijn, spelgebeurtenissen, game_events, sensor_minutes, energie, kruisdraad, echarts, metrics]
code:
  - backend/app/services/game_events.py
  - backend/app/services/sensor_minutes.py
  - backend/app/api/v1/endpoints/metrics.py
  - backend/app/schemas/metrics.py
bijgewerkt: sprint-6b
---

# Metingen (#12)

Concept (sprint 6b, fundament); de documentatie-agent werkt dit bij aan het eind van de sprint.

## Wat het doet

De beheerder ziet op `/metingen` op één tijdas wat de communicator mat, wat de backend ervan maakte en wat het kind
merkte. Het ontwerp staat in `.docs/ontwerp/09-metingen.md`.

## Spelgebeurtenissen

Elke wijziging van energie, opdracht, bericht, onthulling, `device.mode` en elke reset schrijft een rij in
`game_events`, in dezelfde transactie als de wijziging (`record_game_event`). Na de commit gaat hij live als
`{"type": "game_event", ...}` op `/devices/stream` (`publish_pending_game_events`). Een rij wordt nooit gewijzigd.
Migratie `0009_metrics` zette de bestaande opdrachten, rondjes, berichten en onthullingen één keer om
(`detail.backfilled`).

## Minuutwaarden

`sensor_minutes` houdt per apparaat en minuut de sensorwaarden bij, zodat lange periodes snel laden. Bijgewerkt
bij elk logstuk (`log_sync.store_chunk`).
