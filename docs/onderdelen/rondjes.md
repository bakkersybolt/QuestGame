---
onderwerp: Rondjes en de buiten-score
categorie: onderdeel
trefwoorden: [rondjes, outings, buiten-score, open-meteo, renstukken, receiving, closed, evaluated]
code:
  - backend/app/services/outings.py
  - backend/app/services/outdoor_score.py
  - backend/app/services/weather.py
  - backend/app/services/evaluation.py
  - backend/app/api/v1/endpoints/outings.py
bijgewerkt: sprint-6
---

# Rondjes en de buiten-score

Een rondje (`outings`) is een periode buiten die de backend uit het [logboek](logboek.md) knipt. Het resultaat staat
in `outing_results`.

## Buiten-score

Per signaal (elke 10 s) vier termen:

| Term | 1 | 0,5 | 0 | Gewicht |
| :--- | :--- | :--- | :--- | :--- |
| Satellieten | ≥ 6 | 3–5 | < 3 | 0,35 |
| Thuis-wifi | niet gezien (`null`) | < −80 dBm | sterker | 0,35 |
| Temperatuur | binnen 3 °C van Open-Meteo | | verder | 0,2 |
| Vocht | binnen 15 %-punt | | verder | 0,1 |

Een term zonder waarde (niet gemeten, of geen weer) valt weg; de andere gewichten worden naar 1 opgeschaald. Zonder
weer is het dus 0,5 satellieten + 0,5 wifi. Een minuut (hele UTC-minuut) krijgt het gemiddelde van haar signalen,
afgerond op 2 decimalen; zonder signalen de score van de minuut ervoor. Buiten = score ≥ 0,5.

Het weer komt van Open-Meteo (`OPEN_METEO_URL`): één verzoek per dag met alleen het middelpunt van het speelveld,
afgerond op 2 decimalen, 10 s timeout, in het geheugen bewaard per uur. Faalt het, dan vijf minuten geen nieuwe
poging en `weather_used = false`.

## Knippen

- Een rondje begint bij de eerste buitenminuut; gaten van hooguit 2 binnen- of ontbrekende minuten horen erbij.
- Het eindigt bij de laatste buitenminuut en wordt `closed` zodra er na meer dan 2 binnenminuten weer een
  buitenminuut komt (die begint een nieuw rondje), na 5 binnenminuten op rij (`OUTING_CLOSE_INDOOR_MINUTES`), bij
  een nieuwere sessie, of als er 10 minuten geen stuk kwam (`RECEIVING_IDLE_MINUTES`, elke minuut gecontroleerd).
- Pas bij 2 buitenminuten komt er een rij; een korter rondje wordt nooit opgeslagen.
- Tijdens het binnenkomen tellen alleen de stukken zonder gat in `seq` en alleen hele minuten, zodat een gesloten
  rondje nooit meer verandert. Bij stilte of een sessiewissel telt alles wat er is.
- `quest_id` is de opdracht die openstaat op het moment dat het rondje wordt aangemaakt, ook als die nieuwer is dan
  `started_at` (besluit van de leider: de simulator stuurt een log uit het verleden).

## Meten

`measure_outing`: buitenseconden (seconden in buitenminuten), stappen, renstukken en het langste stilstuk (gaten van
hooguit 2 s), de kleinste `target_distance_m` en de tijdlijn per minuut. `close_outing` zet `closed` en roept
`evaluate_outing(first_time=True)` aan; faalt dat, dan blijft het rondje `closed`.

## Statussen en API

`receiving` → `closed` → `evaluated`. `GET /outings`, `GET /outings/{id}` en `POST /outings/{id}/evaluate` (alleen
beheerder; 409 bij `receiving`). Opnieuw berekenen verandert geen energie. Live: `{"type":"outing", "device_id",
"outing_id", "status", "chunks_received"}` op `/devices/stream`. Zie ook [Configuratie](../configuratie.md).
