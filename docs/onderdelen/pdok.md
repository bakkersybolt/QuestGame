---
onderwerp: PDOK (adres zoeken en luchtfoto)
categorie: onderdeel
trefwoorden: [pdok, locatieserver, adres zoeken, geocode, weergavenaam, centroide_ll, nominatim, reserve, luchtfoto, wmts, wms, bronvermelding, attributie, 502, mock_http]
code:
  - backend/app/services/geocoding.py
  - backend/app/services/http.py
  - frontend/src/lib/tiles.ts
bijgewerkt: sprint-2 (concept, track B)
---

# PDOK (adres zoeken en luchtfoto)

PDOK is de gratis kaartdienst van de Nederlandse overheid. De app gebruikt hem voor twee dingen: een adres zoeken
(Locatieserver, via de backend) en de luchtfoto onder de erf-editor (WMTS, rechtstreeks vanuit de browser).

## Adres zoeken

`GET /play-area/geocode?q=` (3–200 tekens) → `services/geocoding.py` `search_address`:

1. **PDOK Locatieserver** (`PDOK_LOCATIESERVER_URL`, `fq=type:adres`, `rows=5`, `fl=weergavenaam,centroide_ll`).
   De naam is `weergavenaam` ("Meenscharweg 39, 8467SC Vegelinsoord"); de positie komt uit `centroide_ll`
   (`POINT(lon lat)`, WGS84).
2. **Nominatim** als reserve, als PDOK faalt of niets vindt (een adres buiten Nederland). Met `addressdetails=1`
   maakt de backend een korte naam ("Domplein 9, 3512JE Utrecht"); zonder adresdelen de eerste drie delen van
   `display_name`, zonder herhalingen. De rem van 1 verzoek per seconde blijft (`nominatim_limiter`).

Beide geven hooguit 5 resultaten, zonder twee met dezelfde naam. 502 "Het adres kon niet worden gezocht, …" komt
alleen als beide falen; vindt PDOK niets en faalt Nominatim, dan is het antwoord een lege lijst. Time-out: 10 s per
dienst. Er wordt niets opgeslagen: de frontend zet met het resultaat de basis en het adres via `PUT /play-area`.

## Luchtfoto

- WMTS `https://service.pdok.nl/hwh/luchtfotorgb/wmts/v1_0/Actueel_orthoHR/EPSG:3857/{z}/{x}/{y}.jpeg`
  (zoom 0–19; de frontend vergroot tot 21).
- Bronvermelding: verplicht op de kaart; de tekst staat bij de laag in `frontend/src/lib/tiles.ts`.
- Valt de luchtfoto uit, dan schakelt de editor naar OSM-tegels met de melding "Luchtfoto niet beschikbaar".
- De WMS (`…/wms/v1_0`, laag `Actueel_orthoHR`) is voor sprint 3 (eigen uitsnede).

## Testen

- Tests gaan nooit online: `mock_http` in `backend/tests/conftest.py`; `PDOK_SAMPLE` in `tests/factories.py`
  (= `tests/fixtures/playfield/pdok_locatieserver.json`).
- End-to-end: met `EXTERNAL_FIXTURES_DIR` (alleen met `DEBUG`) beantwoordt `services/http.py` PDOK uit
  `pdok_locatieserver.json`.

## Zie ook

- [Speelveld](speelveld.md)
- [OpenStreetMap](openstreetmap.md)
- [Configuratie](../configuratie.md)
