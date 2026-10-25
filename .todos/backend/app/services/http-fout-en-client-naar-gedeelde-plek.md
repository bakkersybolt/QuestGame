---
aangemaakt: 2026-10-24
bron: agent
prioriteit: laag
bestanden:
  - backend/app/services/geocoding.py
  - backend/app/services/osm_places.py
  - backend/app/api/deps.py
---

# ExternalServiceError en get_http_client naar een gedeelde plek verplaatsen

## Wat

`ExternalServiceError`, de dependency `get_http_client` (alias `HttpClient`) en `RateLimiter` staan in
`backend/app/services/geocoding.py`; `osm_places.py` importeert ze daaruit. Verplaats ze naar een gedeelde plek
(bijv. `backend/app/services/http.py` voor de fout en de limiter, en de dependency naar `backend/app/api/deps.py`).

## Waarom

Track A van sprint 1 (fase 2) mocht geen gedeelde bestanden wijzigen en zette ze daarom in `geocoding.py`. Een
volgende dienst (Claude API, PDOK en Claude in sprint 2/3, Open-Meteo in sprint 5) zou ze anders uit een geocoding-module importeren.
