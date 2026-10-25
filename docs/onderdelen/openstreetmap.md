---
onderwerp: OpenStreetMap (Nominatim en Overpass)
categorie: onderdeel
trefwoorden: [openstreetmap, osm, nominatim, overpass, adres zoeken, geocode, voorstel maken, map/refresh, reserveserver, time-out, timeout, traag, 502, user-agent, rate limit, rem, mock_http]
code:
  - backend/app/services/geocoding.py
  - backend/app/services/playfield/overpass.py
  - backend/app/services/http.py
  - frontend/src/services/playArea.ts
bijgewerkt: sprint-2
---

# OpenStreetMap (Nominatim en Overpass)

De backend praat met twee gratis diensten van OpenStreetMap: Nominatim als reserve om een adres te zoeken (PDOK gaat voor, zie [PDOK](pdok.md)) en Overpass voor de OSM-laag en het voorstel van doelen. De browser praat er niet zelf mee, alleen met de kaarttegels.

## Hoe het werkt

| | Adres zoeken (reserve) | Voorstel maken |
| :--- | :--- | :--- |
| Endpoint | `GET /play-area/geocode?q=` (3–200 tekens) | `POST /play-area/map/refresh` |
| Dienst | `NOMINATIM_URL/search` (`format=jsonv2`, `limit=5`, `accept-language=nl`) | `OVERPASS_URLS` op volgorde (POST, `around` de basis + `is_in`, `out geom`) |
| Time-out backend | 10 s (`geocoding.TIMEOUT_S`) | 60 s per server (`overpass.TIMEOUT_S`) |
| Time-out frontend | 20 s (`GEOCODE_TIMEOUT_MS`) | 75 s (`MAP_REFRESH_TIMEOUT_MS`) |
| Rem | 1 verzoek per seconde voor alle clients samen (`nominatim_limiter`) | geen |
| Fout of time-out | 502 als PDOK én Nominatim falen | 502 als alle Overpass-servers falen |

1. Faalt een Overpass-server of geeft hij geen `elements`, dan probeert de backend de volgende uit `OVERPASS_URLS` (standaard `OVERPASS_URL` en daarna een reserveserver).
2. Welke objecten een laag of doel worden, en hoe het voorstel wordt samengevoegd, staat in [De game-map](game-map.md).
3. Beide diensten krijgen `User-Agent` `OSM_USER_AGENT`, zoals het gebruiksbeleid van Nominatim vraagt.

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Adres zoeken | `backend/app/services/geocoding.py` |
| Gedeelde HTTP-client, `ExternalServiceError`, `RateLimiter`, fixtures voor e2e | `backend/app/services/http.py` |
| Query en servers met reserve | `backend/app/services/playfield/overpass.py` |
| Time-outs van de frontend | `frontend/src/services/playArea.ts` |

## Beheer en valkuilen

- **Overpass is traag:** in de praktijk 24–37 s, ook voor een klein gebied. De frontend wacht daarom langer dan de backend.
- **Tests gaan nooit online:** de autouse-fixture `mock_http` vervangt `get_http_client` door een `httpx.MockTransport`; e2e gebruikt `EXTERNAL_FIXTURES_DIR`. Zie [Testen](../testen.md).
- Andere servers kies je met `NOMINATIM_URL`, `OVERPASS_URL` en `OVERPASS_URLS` ([configuratie](../configuratie.md)).
- De rem van Nominatim zit in het geheugen van één proces; met meerdere workers geldt hij per worker.

## Zie ook

- [Speelveld en plekken](speelveld.md)
- [De game-map](game-map.md)
