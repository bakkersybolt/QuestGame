---
onderwerp: OpenStreetMap (Nominatim en Overpass)
categorie: onderdeel
trefwoorden: [openstreetmap, osm, nominatim, overpass, adres zoeken, geocode, plekken ophalen, fetch-osm, time-out, timeout, traag, 502, user-agent, rate limit, rem, mock_http]
code:
  - backend/app/services/geocoding.py
  - backend/app/services/osm_places.py
  - frontend/src/services/playArea.ts
bijgewerkt: sprint-1
---

# OpenStreetMap (Nominatim en Overpass)

De backend praat met twee gratis diensten van OpenStreetMap: Nominatim om een adres te zoeken en Overpass om plekken in het speelveld op te halen. De browser praat er niet zelf mee, alleen met de kaarttegels.

## Hoe het werkt

| | Adres zoeken | Plekken ophalen |
| :--- | :--- | :--- |
| Endpoint | `GET /play-area/geocode?q=` (3–200 tekens) | `POST /play-area/places/fetch-osm` |
| Dienst | `NOMINATIM_URL/search` (`format=jsonv2`, `limit=5`, `accept-language=nl`) | `OVERPASS_URL` (POST, Overpass QL met `poly:`-filter op de grens) |
| Time-out backend | 10 s (`geocoding.TIMEOUT_S`) | 60 s (`osm_places.TIMEOUT_S`) |
| Time-out frontend | 20 s (`GEOCODE_TIMEOUT_MS`) | 75 s (`FETCH_OSM_TIMEOUT_MS`) |
| Rem | 1 verzoek per seconde voor alle clients samen (`nominatim_limiter`); latere verzoeken wachten | geen |
| Slaat op | niets; het resultaat verplaatst alleen de kaart | hooguit 100 nieuwe plekken per keer |
| Fout of time-out | 502 "Het adres kon niet worden gezocht, …" | 502 "De plekken konden niet worden opgehaald, …" |

Welke OSM-objecten meekomen (`TAG_KINDS`, in deze volgorde van voorrang):

| Tag | `PlaceKind` |
| :--- | :--- |
| `leisure=playground` / `pitch` / `park` | `playground` / `pitch` / `park` |
| `leisure=picnic_table`, `tourism=picnic_site` | `picnic_table` |
| `amenity=fountain` / `bench` | `fountain` / `bench` |
| `place=square` | `square` |
| `natural=tree`, alleen met `name` | `tree` |

1. Ways en relations komen mee met hun middelpunt (`out center;`); `osm_id` is `"<type>/<id>"`.
2. Een object zonder naam krijgt de Nederlandse naam van zijn soort (`DEFAULT_NAMES`: "Bankje", "Speeltuin").
3. Bekende `osm_id`'s en plekken buiten de grens worden overgeslagen, dus opnieuw ophalen maakt geen dubbelen.
4. Beide diensten krijgen `User-Agent` `OSM_USER_AGENT`, zoals het gebruiksbeleid van Nominatim vraagt.

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Adres zoeken, gedeelde HTTP-client (`get_http_client`), `ExternalServiceError`, `RateLimiter` | `backend/app/services/geocoding.py`, `backend/app/services/http.py` |
| Query, tags, verwerken van het antwoord | `backend/app/services/osm_places.py` |
| Samenvoegen met de bestaande plekken | `backend/app/services/play_area.py` (`merge_osm_places`) |
| Time-outs van de frontend | `frontend/src/services/playArea.ts` |

## Beheer en valkuilen

- **Overpass is traag:** in de praktijk 24–37 s, ook voor een klein gebied, omdat een drukke server de query eerst in een wachtrij zet. De frontend wacht daarom langer dan de backend.
- **Tests gaan nooit online:** de autouse-fixture `mock_http` in `backend/tests/conftest.py` vervangt `get_http_client` door een `httpx.MockTransport`. Zonder handler laat elk verzoek de test falen. Zie [Testen](../testen.md).
- Een andere Nominatim- of Overpass-server kies je met `NOMINATIM_URL` en `OVERPASS_URL` ([configuratie](../configuratie.md)).
- De rem van Nominatim zit in het geheugen van één proces; met meerdere workers geldt hij per worker.

## Zie ook

- [Speelveld en plekken](speelveld.md)
