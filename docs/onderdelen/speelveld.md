---
onderwerp: Speelveld, doelen en erf-onderdelen
categorie: onderdeel
trefwoorden: [speelveld, play area, plekken, doelen, places, grens, boundary, veelhoek, polygon, cirkel, straal, radius, marge, warning_margin, basis, base, adres, geojson, shapely, erf, yard features, onderdelen, palet, kroonstraal, dismissed, user_edited, verslepen, PlaceKind, YardKind]
code:
  - backend/app/models/play_area.py
  - backend/app/models/yard_feature.py
  - backend/app/schemas/play_area.py
  - backend/app/schemas/yard_feature.py
  - backend/app/services/play_area.py
  - backend/app/services/yard_features.py
  - backend/app/services/geometry.py
  - backend/app/api/v1/endpoints/play_area.py
  - backend/app/api/v1/endpoints/yard_features.py
  - frontend/src/views/play-area/
  - frontend/src/components/play-area/
bijgewerkt: sprint-2 (concept, track B)
---

# Speelveld, doelen en erf-onderdelen

Het gebied buiten waarin de quests spelen (scherm #5): twee grenzen, de doelen voor Claude en de erf-onderdelen
voor de kaart. Ontwerp: `.docs/ontwerp/04-datamodel.md` en `05-api-en-toegang.md`; endpoints onder
`/api/v1/play-area` (zie `/docs`).

## Twee grenzen

| Grens | Velden | Betekenis |
| :--- | :--- | :--- |
| Veelhoek | `boundary` (GeoJSON `Polygon`, `[lon, lat]`) | Harde spelgrens: geen doel erbuiten. Nodig voor doelen, OSM-laag en kaart. |
| Cirkel | basis, `radius_m` (20–150, standaard 50), `warning_margin_m` (standaard 10) | Meetgrens voor de controller. |

Basis = `base_lat`/`base_lon`, anders het zwaartepunt van de veelhoek (`resolve_base`). Zone van een punt:
`circle_zone` in `services/playfield/projection.py`.

## Regels

| Onderwerp | Regel |
| :--- | :--- |
| `PUT /play-area` | Als PATCH: ontbrekend = ongewijzigd. Basis alleen samen; beide `null` wist hem. `address: null` wist het adres. |
| Marge | `0 < marge < straal`; komt er maar één mee, dan telt de opgeslagen ander. |
| Zonder veelhoek | Adres en basis opslaan mag; de kaart opent op de basis. |
| Nieuwe veelhoek | Middelpunt = zwaartepunt; doelen erbuiten gaan uit en niet vanzelf weer aan. |
| Doel toevoegen, verslepen, aanzetten | Alleen binnen de veelhoek (422); toevoegen zonder veelhoek 409. |
| OSM-doel bewerken | `name`, `kind` of positie zet `user_edited`: een nieuw voorstel laat het met rust. |
| Doel verwijderen | Eigen doel weg; OSM-doel `dismissed` (nooit meer getoond of voorgesteld, daarna 404). |
| Volgorde | Aan-staande doelen genummerd op afstand (gelijk: `id`), dan de uitgezette zonder nummer. |
| Erf: soort ↔ geometrie | Vast per soort (`YARD_GEOMETRY`): boom `Point`, lijnsoorten `LineString`, rest `Polygon`. Een soort met een ander type alleen met nieuwe `geometry`. |
| Erf: geldig | shapely `is_valid`; een lijn heeft 2 verschillende punten. |
| Erf: kroonstraal | Alleen bij een boom, 0,5–15, standaard 2,5 (`null` = 2,5); een andere soort verliest hem. |
| Erf: ligging | Mag buiten de veelhoek (tekening, geen doel); toevoegen vraagt wel een veelhoek (409). |
| Erf: vergrendeld | `locked` (migratie `0003`). Alleen de frontend handhaaft het: Geoman slaat de laag over (`pmIgnore`) en verwijderen staat uit. De API weigert geen wijziging aan een vergrendeld onderdeel. |

Statuscodes: de foutcodetabel in `.docs/sprints/sprint-2-speelveld-kaart/bouwplan.md`. Een 422 van de service heeft
als `detail` `Controleer de invoer: <reden>`; de frontend toont altijd zijn eigen tekst.

## Geometrie van de veelhoek

| Controle | Grens |
| :--- | :--- |
| Vorm | `Polygon` met één buitenring, geen gaten |
| Punten | minstens 3 verschillende, binnen WGS84 |
| Geldig | snijdt zichzelf niet (`is_valid`) |
| Oppervlak | hooguit 25 km² |
| Binnen | `polygon.covers(point)`: de rand telt mee |

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Regels en response-bouwers | `backend/app/services/play_area.py` |
| Erf-onderdelen | `backend/app/services/yard_features.py`, `endpoints/yard_features.py` |
| Veelhoek controleren | `backend/app/services/geometry.py` |
| Scherm en state | `frontend/src/views/play-area/PlayAreaView.vue`, `frontend/src/composables/usePlayArea.ts` |
| Erf-editor op de kaart | `frontend/src/components/play-area/YardEditor.vue` (in stap 3 alleen-lezen als overlay "Erf") |
| Rechtermuismenu en toetsen | `MapContextMenu.vue`, `frontend/src/lib/yardMenu.ts`, `composables/useYardShortcuts.ts` |
| Ongedaan maken | `frontend/src/composables/useYardHistory.ts`: elke geaccepteerde wijziging, terug met het omgekeerde verzoek; verzoeken lopen na elkaar (`enqueue` in de view) |

## Beheer en valkuilen

- Kolommen veranderen gaat met een Alembic-migratie (zie [Beheer](../beheer.md)).
- `places` en `yard_features` lazy laden faalt in async: gebruik `get_play_area`.
- De kaart-endpoints gebruiken de response-bouwers ook: verander hun signatuur niet zomaar.

## Zie ook

- [OpenStreetMap](openstreetmap.md)
- [De game-map](game-map.md)
- [Inloggen en sessies](inloggen.md)
