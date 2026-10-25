# Fixtures speelveld (Meenscharweg 39)

Testdata voor de kaartmotor en het speelveld (sprint 2). Alleen voor tests en e2e (`EXTERNAL_FIXTURES_DIR`); de app
importeert hier niets uit.

| Bestand | Herkomst | Gebruik |
| :--- | :--- | :--- |
| `osm_raw.json` | Kopie van `.docs/game-design/brainstorm/map-creator/speelveld/osm_raw.json`: een echt Overpass-antwoord (`out geom`) rond Meenscharweg 39, 24-10-2026. © OpenStreetMap-bijdragers (ODbL) | Overpass-mock (`OVERPASS_MEENSCHARWEG`, `mock_http`, e2e) |
| `erf.geojson` | Kopie van `speelveld/erf.geojson`. **Met de hand overgetrokken van Google Maps**: alleen als testfixture, nooit in de app importeren of tonen | `yard_features_from_fixture()` |
| `expected_playfield.json` | Kopie van `speelveld/playfield.json`, de uitvoer van `make_map.py` (Nederlandse soorten en richtingen) | Golden tests: 10 doelen, afstand en richting |
| `expected_map.svg` | Kopie van `speelveld/map.svg` | Visuele vergelijking (track A), `mapSvgSample` in de frontend |
| `pdok_locatieserver.json` | Zelf gemaakt in het formaat van de PDOK Locatieserver (`/free?fq=type:adres`); het tweede adres is verzonnen | `PDOK_SAMPLE`, e2e |
