---
onderwerp: Speelveld en plekken
categorie: onderdeel
trefwoorden: [speelveld, play area, plekken, places, grens, boundary, veelhoek, polygon, geojson, shapely, kaart, leaflet, geoman, osm, eigen plek, uitzetten, PlaceKind]
code:
  - backend/app/models/play_area.py
  - backend/app/schemas/play_area.py
  - backend/app/services/play_area.py
  - backend/app/services/geometry.py
  - backend/app/services/play_area_setup.py
  - backend/app/api/v1/endpoints/play_area.py
  - frontend/src/views/play-area/
  - frontend/src/components/play-area/
bijgewerkt: sprint-1
---

# Speelveld en plekken

Het gebied buiten waarin de quests spelen (scherm #5, stroom A), met de plekken die Claude mag gebruiken. Ontwerp: `.docs/ontwerp/04-datamodel.md` en `05-api-en-toegang.md`. De endpoints staan onder `/api/v1/play-area` (zie `/docs`).

## Hoe het werkt

| Tabel | Belangrijkste velden |
| :--- | :--- |
| `play_areas` | `name`, `boundary` (GeoJSON `Polygon`, `[lon, lat]`; `null` = nog geen grens), `center_lat`, `center_lon` |
| `places` | `play_area_id` (cascade), `name`, `kind`, `lat`, `lon`, `source` (`osm`/`custom`), `osm_id` (`"node/123"`, uniek per speelveld), `enabled` |

`PlaceKind`: `playground`, `bench`, `square`, `park`, `pitch`, `picnic_table`, `fountain`, `tree`, `custom`.

Regels (`services/play_area.py`):

1. Er is altijd precies één speelveld. Bij het opstarten maakt `ensure_play_area` het aan: naam "Speelveld", geen grens, middelpunt `DEFAULT_CENTER_LAT/LON`.
2. `PUT /play-area` controleert de grens (hieronder), zet het middelpunt op het zwaartepunt en zet plekken buiten de nieuwe grens uit. Ze gaan niet vanzelf weer aan.
3. Plekken ophalen, een eigen plek toevoegen en een plek aanzetten kan alleen binnen de grens; zonder grens geeft het 409 of 422.
4. Een eigen plek mag weg, een OSM-plek alleen uit (409).
5. Elk antwoord sorteert de plekken: aan vóór uit, dan op naam (hoofdletterongevoelig), dan op `id`. De frontend sorteert niet zelf. Coördinaten worden niet afgerond.

Geometrie (`services/geometry.py`, met `shapely`):

| Controle | Grens |
| :--- | :--- |
| Vorm | `Polygon` met precies één buitenring, geen gaten |
| Punten | minstens 3 verschillende, binnen WGS84 |
| Geldig | snijdt zichzelf niet (`is_valid`) |
| Oppervlak | hooguit 25 km² (lokale projectie, geen `pyproj`) |
| Binnen | `polygon.covers(point)`: de rand telt mee |

Een fout wordt een 422 met "Controleer de invoer: <reden>".

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Modellen en schema's | `backend/app/models/play_area.py`, `backend/app/schemas/play_area.py` |
| Regels en response-bouwers | `backend/app/services/play_area.py` |
| Ophalen uit OpenStreetMap | zie [OpenStreetMap](openstreetmap.md) |
| Scherm en state | `frontend/src/views/play-area/PlayAreaView.vue`, `frontend/src/composables/usePlayArea.ts` |
| Kaart (Leaflet + Geoman) | `frontend/src/components/play-area/PlayAreaMap.vue` |
| Labels en iconen per soort | `frontend/src/lib/places.ts` |

## Beheer en valkuilen

- Geen Alembic: `create_all` maakt de tabellen aan. Een kolom wijzigen vraagt eerst een migratie-setup (skill `database-architect`).
- `play_area.places` lazy laden faalt in async: gebruik `selectinload` (zoals `get_play_area`).
- Alle Leaflet-code zit in `PlayAreaMap.vue`; schermtests vervangen het door een stub. Tekenen met Geoman is alleen met de hand getest.
- De Nederlandse labels per soort staan in de frontend; de backend gebruikt ze alleen als naam van een OSM-plek zonder naam.

## Zie ook

- [OpenStreetMap](openstreetmap.md)
- [Inloggen en sessies](inloggen.md)
