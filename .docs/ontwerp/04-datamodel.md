# Datamodel

Alle tabellen, velden en enum-waarden zijn Engels (zie de taalconventie in de projectcontext). Elke tabel heeft `id` (int, primaire sleutel), `created_at` en `updated_at`.

De tabellen `devices`, `telemetry` en `commands` bestaan al (`backend/app/models/device.py`). Sprint 4 gaf `devices` twee velden uit het laatste `info`-bericht (migratie `0004_device_ip_reset_reason`):

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| ip | string(45) | nee | IP-adres van de controller in het netwerk |
| reset_reason | string(16) | nee | Reden van de laatste opstart, een van `reset_reasons` in `contract/messages.json` (bijv. `power_on`, `ota_rollback`); een onbekende waarde wordt niet geweigerd |

`latency_ms` van een commando wordt berekend (`acked_at - created_at`) en niet opgeslagen. Live data (topic `live`) komt niet in de database. Verder blijven de tabellen zoals ze zijn.

## play_areas

Het speelveld. In de PoC is er één; de backend maakt het bij het opstarten aan als het ontbreekt (naam "Speelveld", nog zonder grens, middelpunt uit `DEFAULT_CENTER_LAT`/`DEFAULT_CENTER_LON`, standaard het midden van Nederland).

Er zijn twee grenzen (besluit speelveld 2.0, sprint 2):

- **De veelhoek** (`boundary`) is de harde spelgrens: er ligt nooit een questdoel buiten. Verplicht voor doelen, de OSM-laag en de kaart.
- **De cirkel** rond de basis (`radius_m`, `warning_margin_m`) is de meetgrens voor de controller ("X meter vanaf huis"): oranje vanaf `radius_m - warning_margin_m`, rood buiten `radius_m`. De cirkel mag deels buiten de veelhoek vallen.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| name | string(100) | ja | |
| boundary | JSON | nee | Veelhoek als GeoJSON `Polygon` (WGS84, `[lon, lat]`, één buitenring, hooguit 25 km²). `null` = nog geen grens getekend (besluit sprint 1) |
| center_lat | float | ja | Middelpunt, voor het centreren van de kaart; bij opslaan het zwaartepunt van de grens |
| center_lon | float | ja | |
| address | string(200) | nee | Het gekozen adres (weergavenaam van PDOK of Nominatim) |
| base_lat | float | nee | De basis: het adrespunt, middelpunt van de cirkel. Leeg = het zwaartepunt van de veelhoek |
| base_lon | float | nee | |
| radius_m | float | ja | Straal van de cirkel, 20–150, standaard 50 |
| warning_margin_m | float | ja | Breedte van de waarschuwingszone binnen de cirkel, groter dan 0 en kleiner dan `radius_m`; standaard `min(10, 0.25 × radius_m)` |
| map_layers | JSON | nee | De bewerkte OSM-laag (gebouwen, vlakken, wegen, paden, waterlopen, barrières, bomen) in WGS84, met het basisgebouw gemarkeerd. Zo is de kaart opnieuw te tekenen zonder netwerk |
| osm_fetched_at | datetime | nee | Moment van de laatste "Voorstel maken" |

## places

De questdoelen in het speelveld: voorgesteld uit OpenStreetMap of zelf toegevoegd. Alles is aanpasbaar (besluit speelveld 2.0).

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| play_area_id | FK → play_areas | ja | |
| name | string(100) | ja | Uit OSM, of zelf gekozen ("de grote eik"). Een OSM-plek zonder naam krijgt de Nederlandse naam van zijn soort ("Bankje"); water krijgt de `name`-tag of het soort water ("Sloot", "Vaart") |
| kind | string(32) | ja | Vaste set (`PlaceKind`): `playground`, `bench`, `square`, `park`, `pitch`, `picnic_table`, `fountain`, `tree`, `water`, `bridge`, `gate`, `stile`, `post_box`, `info_board`, `waste_basket`, `street_lamp`, `flagpole`, `shed`, `lawn`, `yard`, `path` of `custom` |
| lat | float | ja | Altijd binnen de veelhoek |
| lon | float | ja | |
| source | string(8) | ja | `osm` of `custom` |
| osm_id | string(32) | nee | `"<type>/<id>"`, bijv. `node/123`. Uniek per speelveld als gevuld; voorkomt dubbele plekken bij opnieuw ophalen |
| enabled | bool | ja | Standaard `true`. Uit = Claude gebruikt de plek niet; plekken die buiten een nieuwe grens vallen, gaan uit |
| user_edited | bool | ja | Standaard `false`. Wordt `true` zodra de beheerder een OSM-doel hernoemt, versleept of van soort verandert; "Voorstel maken" laat het dan met rust |
| dismissed | bool | ja | Standaard `false`. Een verwijderd OSM-doel blijft als `dismissed` bestaan, zodat het bij "Voorstel maken" niet terugkomt; het staat niet in de lijsten |

Niet opgeslagen maar bij het lezen berekend vanaf de basis: `number` (oplopend op afstand, alleen aan-staande doelen), `distance_m` (1 decimaal), `direction` (`N`, `NO`, `O`, `ZO`, `Z`, `ZW`, `W`, `NW`) en `bearing_deg`.

## yard_features

De gedetailleerde laag van het erf: onderdelen uit een vast palet die de beheerder op de luchtfoto zet (of die de AI-scan voorstelt, sprint 3). Ze sturen de tekening van de kaart; questdoelen zijn `places`.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| play_area_id | FK → play_areas | ja | |
| kind | string(32) | ja | Vaste set (`YardKind`), met per soort een vaste geometrie: punt `tree`; vlak `tree_belt`, `lawn`, `paved`, `garden`, `water`, `playground`, `sand`, `shed`; lijn `path`, `hedge`, `fence`, `wall`, `ditch`, `stream` |
| geometry | JSON | ja | GeoJSON `Point`, `LineString` of `Polygon` (WGS84), passend bij `kind` |
| label | string(100) | nee | Bijv. "Bomensingel noord" |
| crown_radius_m | float | nee | Alleen bij `tree`: kroonstraal, 0,5–15 m, standaard 2,5 |
| needs_check | bool | ja | Standaard `false`; "Nog controleren" (onzeker, of een voorstel van de AI-scan) |
| locked | bool | ja | Standaard `false`; vergrendeld: vorm en plek liggen vast op de kaart (wel te selecteren en te ontgrendelen) |
| source | string(8) | ja | `user` of `ai` (sprint 3) |
| aerial_photo_id | FK → aerial_photos | nee | Sprint 3: de luchtfoto waaruit de AI-scan dit voorstelde |

## aerial_photos (sprint 3)

Luchtfoto's om op te tekenen en te scannen: een uitsnede van de PDOK-luchtfoto of een eigen upload.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| play_area_id | FK → play_areas | ja | |
| source | string(8) | ja | `pdok` of `upload` |
| file_path | string(255) | ja | Relatief pad onder `UPLOAD_DIR` (in productie onder `/data`); EXIF is verwijderd |
| width_px | int | ja | |
| height_px | int | ja | |
| corners | JSON | nee | Drie hoekpunten (linksboven, rechtsboven, linksonder) als `[lon, lat]`; bepalen de omrekening pixel ↔ lat/lon. Leeg = nog niet uitgelijnd. Bij `pdok` direct gevuld |
| opacity | float | ja | 0–1, standaard 0,7; alleen voor de weergave |
| scanned_at | datetime | nee | Laatste AI-scan |

## players

De speler. In de PoC is er één rij.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| name | string(50) | ja | Claude gebruikt het in het verhaal |
| age | int | nee | 6–14; Claude stemt de toon erop af |

## chapters

Een hoofdstuk van het verhaal.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| player_id | FK → players | ja | |
| number | int | ja | Uniek per speler, oplopend vanaf 1 |
| title | string(200) | ja | |
| text | text | ja | Het verhaal |
| ai_model | string(64) | ja | Het Claude-model dat het schreef |

## quests

De quest bij een hoofdstuk (1 op 1).

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| chapter_id | FK → chapters | ja | Uniek |
| quest_type | string(32) | ja | Een sleutel uit de questcatalogus (in de code) |
| params | JSON | ja | Gecontroleerd tegen het schema van het type, bijv. `{"runs": 3, "seconds": 20}` |
| place_id | FK → places | nee | Plek waar de quest (deels) speelt |
| instruction | text | ja | De opdracht in woorden voor de speler |
| status | string(16) | ja | Zie hieronder; standaard `open` |
| command_id | FK → commands | nee | Het laatste `start_quest`-commando |

Statussen en overgangen: `open` → `sent` (de controller heeft `start_quest` bevestigd) → `completed` of `failed`. Na `failed` mag de quest opnieuw naar `sent`. Er staat hooguit één quest tegelijk op `open` of `sent`.

## outings

Eén rondje buiten.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| device_pk | FK → devices | ja | |
| session_id | string(36) | ja | Gemaakt door de controller; uniek per apparaat |
| quest_id | FK → quests | nee | De quest die bij vertrek openstond; leeg = vrij buiten spelen zonder quest |
| started_at | datetime | ja | Volgens de klok van de controller |
| ended_at | datetime | nee | Gevuld zodra het laatste stuk binnen is |
| status | string(16) | ja | Zie hieronder; standaard `receiving` |

Statussen en overgangen: `receiving` (stukken komen binnen) → `complete` (alle stukken binnen) → `evaluated` (het resultaat is berekend). Een rondje kan opnieuw worden berekend (`evaluated` → `evaluated`), bijv. na het aanpassen van de formule.

## outing_chunks

De logstukken van een rondje, zoals de controller ze stuurt.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| outing_id | FK → outings | ja | |
| seq | int | ja | Uniek per rondje; een dubbel stuk wordt genegeerd |
| lines | JSON | ja | Regels met tijdstempel: `activity` per seconde, buiten-signalen per 10 s, batterij per 60 s |

## outing_results

Wat de backend uit een rondje berekende (1 op 1).

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| outing_id | FK → outings | ja | Uniek |
| outdoor_seconds | int | ja | Tijd buiten volgens de buiten-score |
| runs | JSON | ja | Lijst van renstukken, per stuk begin en duur in seconden |
| passed | bool | nee | Leeg als het rondje geen quest had |
| details | JSON | ja | Per eis van de quest: gevraagd, gemeten en gehaald |

## raw_recordings

Kalibratie-opnames met `record_raw`.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| device_pk | FK → devices | ja | |
| label | string(8) | ja | Wat de speler deed: `run`, `walk` of `still` |
| sample_rate_hz | int | ja | Standaard 50 |
| samples | JSON | ja | Ruwe IMU-waarden (versnelling, eventueel gyroscoop) |

## Questcatalogus (in de code)

De catalogus staat niet in de database maar in de backend. Elk type heeft een vast schema met grenzen, zodat de backend Claude's antwoord kan controleren. Eerste typen voor de PoC:

| quest_type | Parameters (grenzen) | Gemeten met |
| :--- | :--- | :--- |
| `run_intervals` | `runs` 1–5, `seconds` 10–60 | `activity` = `run` |
| `stand_still` | `seconds` 10–120, optioneel `place_id` | `activity` = `still` (de plek pas na de PoC met GPS) |
| `be_outside` | `minutes` 5–60 | buiten-score |

## Relaties

| Van | Naar | Soort | Bij verwijderen |
| :--- | :--- | :--- | :--- |
| play_areas | places | één-op-veel | meeverwijderen |
| play_areas | yard_features | één-op-veel | meeverwijderen |
| play_areas | aerial_photos | één-op-veel | meeverwijderen (ook het bestand) |
| aerial_photos | yard_features | één-op-veel | loskoppelen (`aerial_photo_id` leeg) |
| places | quests | één-op-veel | loskoppelen (`place_id` leeg) |
| players | chapters | één-op-veel | meeverwijderen |
| chapters | quests | één-op-één | meeverwijderen |
| quests | outings | één-op-veel (meerdere pogingen) | loskoppelen |
| devices | outings | één-op-veel | meeverwijderen |
| outings | outing_chunks | één-op-veel | meeverwijderen |
| outings | outing_results | één-op-één | meeverwijderen |
| devices | raw_recordings | één-op-veel | meeverwijderen |
| commands | quests | één-op-veel (`command_id`) | loskoppelen |

## Bewaren

- `outing_chunks` en `raw_recordings` worden na 30 dagen opgeruimd (instelling, zoals `TELEMETRY_KEEP_DAYS`).
- `outings`, `outing_results`, `chapters` en `quests` blijven bewaard.

## Historie

Geen wijzigingslog: er is één beheerder.
