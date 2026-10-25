---
onderwerp: Game-map (kaartmotor, voorstel van doelen, SVG en playfield.json)
categorie: onderdeel
trefwoorden: [game-map, kaart, kaartmotor, voorstel maken, map/refresh, map.svg, playfield.json, overpass, map_layers, basisgebouw, privacy, doelen, selectie, erf, make_map]
code:
  - backend/app/services/playfield/
  - backend/app/services/play_area_map.py
  - backend/app/api/v1/endpoints/play_area_map.py
bijgewerkt: sprint-2 (concept, track A)
---

# Game-map

De kaartmotor maakt van OpenStreetMap en het ingetekende erf een schetskaart (SVG), een voorstel van questdoelen en
`playfield.json`. Het gedrag komt uit het prototype `.docs/game-design/brainstorm/map-creator/make_map.py`; de code is opgeknipt
in pure functies in `backend/app/services/playfield/`.

## Routes

| Route | Doet | Fouten |
| :--- | :--- | :--- |
| `POST /play-area/map/refresh` | "Voorstel maken": Overpass ophalen, OSM-laag opslaan, doelen samenvoegen. Geeft `MapRefreshResult` (`added`, `updated`, `kept_edited`, `base_found`, `layer_counts`) | 409 geen veelhoek, 502 alle Overpass-servers falen (60 s per server) |
| `GET /play-area/map.svg` | De kaart (`image/svg+xml`), uit de opgeslagen laag; geen netwerk nodig | 409 geen veelhoek |
| `GET /play-area/playfield.json` | Het speelveld voor de AI (schema `Playfield`) | 409 geen veelhoek |

## Modules

| Module | Inhoud |
| :--- | :--- |
| `projection.py` | (fundament) lokale meters rond de basis: x oost, y **zuid**; afstand, richting, cirkel |
| `geometry.py` | `join_rings`, `point_in_ring`, `nearest_point`, `centroid`, `bbox` |
| `overpass.py` | `query_radius` (r·1,4+10, r = straal of verste hoek van de veelhoek), `build_query` (`around` + `is_in`/`pivot`, `out geom`), `fetch_osm` over `OVERPASS_URLS` |
| `classify.py` | vlakklassen en kleuren, weg- en slootbreedtes, doelsoorten met Nederlandse labels en prioriteit |
| `extract.py` | dataclasses (`MapLayers`, `Building`, `Candidate`, …), `extract`, `find_base_building`, `layers_to_json`/`layers_from_json` |
| `yard.py` | erf-onderdelen → `MapLayers`; eigen doelen → kandidaten; schuur-doel in een gebouw = eigen bijgebouw |
| `targets.py` | `propose_targets`: de selectie |
| `render_svg.py` | `render_svg(layers, MapView)` |
| `export.py` | `build_playfield(PlayAreaRead, layers, datum)` |

## Lagen

- **OSM-laag** (`play_areas.map_layers`, JSON in WGS84 `[lon, lat]`): `areas`, `roads` (met breedte en naam),
  `paths`, `waterlines`, `barriers`, `buildings` (alleen ring + `base`), `trees`, plus `base_building_found` en
  `version`. Kandidaten worden niet opgeslagen: die worden `places`.
- **Erf** (`yard_features`): wordt bij elke kaart opnieuw omgezet en over de OSM-laag gelegd. Een onbekende soort
  geeft een waarschuwing in de log en wordt overgeslagen.
- **Basisgebouw:** het OSM-gebouw waar de basis in ligt, anders het dichtstbijzijnde binnen 15 m.

## Selectieregels (voorstel)

1. Alleen kandidaten binnen de **veelhoek** (shapely `covers`).
2. Eigen doelen eerst (prioriteit 0), daarna OSM op prioriteit en afstand.
3. Eén doel per OSM-object; dezelfde soort binnen 3 m is dubbel.
4. Hooguit 3 waterpunten en hooguit `PLAYFIELD_MAX_TARGETS` (20) in totaal.
5. Samenvoegen op `osm_id`: nieuw → toevoegen; bestaand en niet aangepast → nieuwe positie, naam en soort;
   `user_edited` → blijft (`kept_edited`); `dismissed` → doet niet mee. OSM-doelen die niet meer voorgesteld worden
   blijven staan.

Water krijgt de `name`-tag of het soortlabel ("Sloot", "Water"); andere doelen "Bankje 'naam'" of "Bankje".

## Privacy

Een gebouw dat niet de basis is krijgt nooit een label of doel: gebouwen bewaren geen tags, een gebouw is nooit een
kandidaat, en een straatnaam wordt niet op een buurgebouw gezet. Bronvermelding "© OpenStreetMap-bijdragers (ODbL)"
staat op de SVG en in `playfield.json` (`attribution`).

## De SVG

Zoals het prototype (schetsfilter, papier, bomen, straatnamen, kompas, schaalbalk), met deze verschillen: het
donkere masker ligt buiten de **veelhoek** (met een dunne rand), de cirkel (oranje waarschuwing, rode grens,
"GRENS · 50 m") ligt rond de basis, geen emoji en geen externe fonts. Het beeld is de straal × 1,32, of de veelhoek
+ 4 m als die groter is. Doelnummers komen uit `build_play_area_read`.

## `playfield.json`

Velden van de brainstorm (`address`, `center` = basis, `radius_m`, `warning_radius_m`, `boundary` = de cirkel als
veelhoek, `base_building_found`, `counts`, `pois`, `generated`, `attribution`) plus `boundary_polygon` en `circle`.
`pois` zijn de aan-staande doelen met `id` = nummer, `place_id`, Engelse `kind` en `direction`, `distance_m`,
`bearing_deg`, `source` (`osm`/`custom`) en `osm_id`.

## Testen

Golden tests: `test_playfield_golden.py` (Meenscharweg 39). Overpass gaat via `mock_http` met `osm_raw.json`.
