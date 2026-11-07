---
onderwerp: Rondjes en de buiten-score
categorie: onderdeel
trefwoorden: [rondjes, outings, buiten-score, open-meteo, renstukken, beoordeling, energie, receiving, closed, evaluated]
code:
  - backend/app/models/outing.py
  - backend/app/schemas/outing.py
  - backend/app/api/v1/endpoints/outings.py
  - backend/app/services/outings.py
  - backend/app/services/evaluation.py
bijgewerkt: sprint-6
---

# Rondjes en de buiten-score

> Stub uit het fundament van sprint 6. Track A legt hier de formule van de buiten-score en het knippen van rondjes
> vast, track B de beoordeling.

Een rondje (`outings`) is een periode buiten die de backend uit het [logboek](logboek.md) knipt. Het resultaat staat
in `outing_results`.

## Statussen

| Status | Betekenis |
| :--- | :--- |
| `receiving` | Er komen nog stukken binnen; het rondje kan groeien |
| `closed` | Afgesloten na 5 binnenminuten op rij (`OUTING_CLOSE_INDOOR_MINUTES`) of een nieuwe sessie |
| `evaluated` | Beoordeeld; "Opnieuw berekenen" verandert de meting, niet de energie |

## API

`GET /outings`, `GET /outings/{id}` en `POST /outings/{id}/evaluate`, alleen voor de beheerder. Zie
[Configuratie](../configuratie.md) voor `OPEN_METEO_URL` en `LOG_KEEP_DAYS`.
