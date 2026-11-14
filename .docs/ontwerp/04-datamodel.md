# Datamodel

Alle tabellen, velden en enum-waarden zijn Engels (zie de taalconventie in de projectcontext). Elke tabel heeft `id` (int, primaire sleutel), `created_at` en `updated_at`.

De tabellen `devices`, `telemetry` en `commands` bestaan al (`backend/app/models/device.py`). Sprint 4 gaf `devices` twee velden uit het laatste `info`-bericht (migratie `0004_device_ip_reset_reason`):

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| ip | string(45) | nee | IP-adres van de controller in het netwerk |
| reset_reason | string(16) | nee | Reden van de laatste opstart, een van `reset_reasons` in `contract/messages.json` (bijv. `power_on`, `ota_rollback`); een onbekende waarde wordt niet geweigerd |

Voor de onboarding (besluit 2026-11-07) krijgt `devices` er drie velden bij:

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| login_code | string(4) | nee | De code van 4 cijfers onder de schroefdop. De beheerder kiest hem bij het instellen (`provision_device.py`) of op #9 Apparaten. Leesbaar bewaard: hashen helpt bij 10.000 mogelijkheden niet, de inlogrem doet het werk. Uniek als gevuld |
| player_id | FK → players | nee | Gezet bij de eerste geslaagde inlog met de code; leeg = nog niet gekoppeld |
| mode | string(16) | ja | De laatst gestuurde toestand voor de kop: `unlinked` (standaard), `low_energy` of `connected`; gaat retained naar het topic `mode` |

Voor het kompas (sprint 5b, migratie `0007_compass`):

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| compass_mode | string(8) | ja | `off`, `north` of `quest` (standaard). De backend rekent `quest` om naar `target` (plek van de open `go_to_place`-quest) of `off`, en publiceert dat retained op het topic `compass`. `DeviceRead.compass` geeft `{mode, target}` met `target` = `{quest_id, place_id, place_name, radius_m}` of `null`; geen coördinaten |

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
| comm_energy | int | ja | Communicatie-energie, 0–100, standaard 5 |
| buddy_element | string(8) | ja | Het maatje: het element van het jaargetijde bij de start (`fire` zomer, `wind` herfst, `ice` winter, `water` lente). Gezet bij het koppelen |
| onboarded_at | datetime | nee | Moment van de eerste koppeling (stap 3 van stroom D) |

De kleur van de beelden uit Overzij volgt in de PoC uit `comm_energy` en wordt niet apart opgeslagen (aanname).

## guardians

De vier wachters zoals de speler ze ziet. Vier rijen per speler, aangemaakt bij het koppelen.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| player_id | FK → players | ja | |
| element | string(8) | ja | `fire`, `wind`, `ice`, `water`; uniek per speler |
| status | string(8) | ja | `offline` (standaard) of `online` |
| revealed_at | datetime | nee | Vanaf dit moment toont het scherm de naam (Wian, Ysa, …); leeg = alleen het element |

De namen en kleuren staan in de code (en in de game bible), niet in de database.

## messages

Berichten op het controlescherm.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| player_id | FK → players | ja | |
| guardian_element | string(8) | nee | Afzender; leeg = de communicator zelf (bijv. "Energie laag!") |
| kind | string(8) | ja | `text` of `video` (in de PoC een ruisend videoscherm zonder beeld) |
| template_key | string(64) | nee | Voor vaste berichten, bijv. `onboarding_first_contact`; uniek per speler als gevuld, zodat een vast bericht niet dubbel komt |
| text | text | ja | De volledige tekst |
| clarity | int | ja | 0–100: hoeveel er doorkomt. De frontend vervangt de rest door ▒ op vaste plekken (afgeleid van het bericht-id, zodat het niet verspringt) |
| read_at | datetime | nee | |

## meters

De meters en lampjes van de communicator op het controlescherm. Negen rijen per speler, aangemaakt bij het koppelen.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| player_id | FK → players | ja | |
| key | string(16) | ja | `temperature`, `compass`, `battery` (meters); `connection`, `movement`, `location`, `light`, `microphone`, `camera` (lampjes); uniek per speler |
| state | string(16) | ja | `working` of `needs_repair` |

Startstand (aanname, optie 1 uit `.docs/open-vragen/meters-op-controlescherm.md`): `battery`, `movement` en `connection` werken, de rest moet gerepareerd worden. De waarde van een werkende meter komt uit de laatste telemetrie van de gekoppelde communicator; `connection` toont "zwak" zolang `comm_energy` onder 50 is.

## chapters

Een hoofdstuk van het verhaal (na de onboarding; de vorm verschuift naar berichten van wachters).

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| player_id | FK → players | ja | |
| number | int | ja | Uniek per speler, oplopend vanaf 1 |
| title | string(200) | ja | |
| text | text | ja | Het verhaal |
| ai_model | string(64) | ja | Het Claude-model dat het schreef |

## quests

Een opdracht. Los van hoofdstukken: de eerste opdracht komt van de communicator zelf.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| player_id | FK → players | ja | |
| chapter_id | FK → chapters | nee | Gevuld als Claude de opdracht in een hoofdstuk gaf; uniek als gevuld |
| source | string(16) | ja | `onboarding`, `chapter`, `follow_up` of `test` (testopdracht van de beheerder op #9, sprint 5b) |
| parent_quest_id | FK → quests | nee | Bij een vervolgopdracht: de opdracht die deels gehaald werd |
| quest_type | string(32) | ja | Een sleutel uit de questcatalogus (in de code) |
| params | JSON | ja | Gecontroleerd tegen het schema van het type, bijv. `{"runs": 3, "seconds": 20}` |
| place_id | FK → places | nee | Plek waar de quest (deels) speelt |
| instruction | text | ja | De opdracht in woorden voor de speler |
| energy_reward | int | ja | Energie bij helemaal gehaald; bij deels gehaald naar rato. De eerste opdracht: 30 (van 5% naar 35%) |
| status | string(16) | ja | `open` (standaard), `completed`, `partial` of `cancelled` |

Statussen en overgangen: `open` → `completed` (alles gehaald) of `partial` (deels: de energie naar rato telt, en de backend maakt meteen een vervolgopdracht met `source` `follow_up` voor wat ontbrak). `open` → `cancelled` (sprint 5b): afgebroken door een nieuwe testopdracht, of de testopdracht wordt gestopt; telt niet mee voor energie. Een opdracht gaat nooit terug naar `open`. Er staat hooguit één opdracht tegelijk op `open`. De status `sent` en `command_id` vervallen: de communicator kent de opdracht niet.

## log_sessions

Het continue log van de communicator, per opstart (sprint 6, migratie `0008_outings`).

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| device_pk | FK → devices | ja | |
| session_id | string(36) | ja | Gemaakt door de communicator bij het opstarten (8 hextekens); uniek per apparaat `(device_pk, session_id)` |
| boot_epoch | bigint | nee | Unix-seconden van de opstart; leeg zolang de communicator nooit NTP had (die stukken tellen niet mee voor rondjes). Een later stuk met tijd vult hem aan |
| started_at | datetime | nee | De eerste regel van het log (`boot_epoch` + `start_ms`); leeg zonder tijd |
| last_line_at | datetime | nee | Tijdstempel van de laatste ontvangen regel; leeg zonder tijd |

## log_chunks

De logstukken zoals de communicator ze stuurt (één minuut per stuk; formaat in `03-hardware-en-koppeling.md`).

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| log_session_id | FK → log_sessions | ja | |
| seq | int | ja | Uniek per sessie `(log_session_id, seq)`; een dubbel stuk wordt niet opnieuw opgeslagen, wel opnieuw bevestigd |
| start_ms | bigint | ja | Uptime van de eerste seconde |
| payload | JSON | ja | Het ruwe bericht (`activity`, `steps`, `signals`), zoals ontvangen |
| received_at | datetime | ja | Wanneer het binnenkwam (index; opruimen na `LOG_KEEP_DAYS`). Geen `created_at`/`updated_at` |

## outings

Een **buiten-periode** (rondje): door de backend uit het log afgeleid (niet door de communicator gestart).

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| device_pk | FK → devices | ja | Index `(device_pk, started_at)` |
| log_session_id | FK → log_sessions | nee | De sessie waaruit het rondje komt; loskoppelen bij verwijderen |
| quest_id | FK → quests | nee | De opdracht die openstond toen de rij werd gemaakt (de simulator stuurt tijden in het verleden, dus geen vergelijking met `quests.created_at`) |
| started_at | datetime | ja | De eerste buitenminuut (score ≥ 0,5) |
| ended_at | datetime | nee | De laatste buitenminuut; leeg zolang het rondje `receiving` is |
| status | string(16) | ja | `receiving` (stukken komen nog binnen, kan groeien) → `closed` (afgesloten, wordt berekend) → `evaluated` |

Regels: gaten van hooguit 2 binnenminuten horen erbij. Het rondje sluit na 5 binnenminuten op rij (`OUTING_CLOSE_INDOOR_MINUTES`), als er na meer dan 2 binnenminuten weer een buitenminuut komt (die begint een nieuw rondje), bij een sessiewissel, of als het laatste stuk meer dan 10 minuten geleden binnenkwam. Een rondje van minder dan 2 buitenminuten krijgt geen rij; een `receiving`-rondje dat bij een nieuwe berekening geen buitenminuten meer heeft, wordt verwijderd. Een rondje kan opnieuw worden berekend (`evaluated` → `evaluated`, `POST /outings/{id}/evaluate`); dat verandert alleen de meting, `fraction` en `passed`, nooit de energie.

## outing_results

Wat de backend uit een buiten-periode berekende (1 op 1).

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| outing_id | FK → outings | ja | Uniek |
| outdoor_seconds | int | ja | Tijd buiten volgens de buiten-score |
| steps | int | ja | Stappen in de periode |
| runs | JSON | ja | Alle renstukken `[{start_s, duration_s}]` (seconden vanaf het begin van het rondje); een renstuk telt mee voor `run_intervals` als het ≥ `seconds` − 2 duurt |
| passed | bool | nee | Leeg als er geen opdracht openstond |
| fraction | float | nee | Gehaald deel 0–1 (naar rato); leeg zonder opdracht |
| energy_gained | int | ja | `round(energy_reward × fraction)` (half naar boven, deels hooguit beloning − 1), opgeteld bij `players.comm_energy` (hooguit 100); alleen bij de eerste beoordeling |
| details | JSON | ja | Per eis: `{requirement, asked, measured, met}` |
| timeline | JSON | ja | Per minuut `{minute, activity: {s, w, r}, outdoor_score}`, zodat #7 niet opnieuw rekent |
| weather_used | bool | ja | `false` als Open-Meteo geen weer gaf: de score telt dan alleen satellieten en wifi |
| settings_version | int | ja | De versie van `game_settings` waarmee dit resultaat is berekend (0 = de standaarden; besluit 2026-11-14) |

## raw_recordings

Kalibratie-opnames met `record_raw`.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| device_pk | FK → devices | ja | |
| label | string(8) | ja | Wat de speler deed: `run`, `walk` of `still` |
| sample_rate_hz | int | ja | Standaard 50 |
| samples | JSON | ja | Ruwe IMU-waarden (versnelling, eventueel gyroscoop) |

## game_settings

De spelinstellingen in versies (besluit 2026-11-14, [09-metingen.md](09-metingen.md)). De definities (sleutel, standaard, bereik, eenheid, groep) staan in de code; de database bewaart alleen de gekozen waarden.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| version | int | ja | Oplopend, uniek |
| values | JSON | ja | `{sleutel: waarde}` voor alle instellingen; een ontbrekende sleutel krijgt de standaard uit de code |
| note | string(200) | nee | Korte notitie van de beheerder |
| is_active | bool | ja | Precies één versie is actief |

Zonder rij gelden de standaarden uit de code (versie 0). Terugzetten maakt een nieuwe versie met oude waarden; een versie wordt nooit gewijzigd of verwijderd.

## game_events

Wat er in het spel gebeurde, met tijd, zodat de tijdlijn op #12 de meters kan tekenen. Alleen toevoegen, nooit wijzigen.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| player_id | FK → players | ja | Index `(player_id, occurred_at)` |
| occurred_at | datetime | ja | |
| kind | string(32) | ja | `energy_changed`, `quest_opened`, `quest_completed`, `quest_partial`, `quest_cancelled`, `message_received`, `guardian_revealed`, `mode_changed`, `onboarding_reset` |
| energy_before, energy_after | int | nee | Bij `energy_changed` |
| quest_id | FK → quests | nee | |
| outing_id | FK → outings | nee | Het rondje dat de wijziging veroorzaakte |
| message_id | FK → messages | nee | |
| detail | JSON | nee | Bijv. `{mode: "connected"}` of `{guardian: "wind"}` |

Een migratie zet bestaande rondjes, opdrachten, berichten en onthullingen één keer om naar gebeurtenissen.

## sensor_minutes

Minuutwaarden per apparaat, zodat lange periodes op #12 snel laden. Bijgewerkt bij elk logstuk; opnieuw op te bouwen uit `log_chunks`.

| Veld | Type | Verplicht | Opmerking |
| :--- | :--- | :--- | :--- |
| device_pk | FK → devices | ja | Uniek `(device_pk, minute)` |
| minute | datetime | ja | Hele UTC-minuut |
| activity | JSON | ja | Seconden `{s, w, r}` |
| steps | int | ja | |
| values | JSON | ja | Per sleutel uit `log_keys` `{avg, min, max}` of `null` als niet gemeten |
| outdoor_score | float | nee | Met de actieve instellingen |
| weather | JSON | nee | `{temp_c, humidity}` van Open-Meteo, als bekend |

## Questcatalogus (in de code)

De catalogus staat niet in de database maar in de backend. Elk type heeft een vast schema met grenzen, zodat de backend Claude's antwoord kan controleren. Eerste typen voor de PoC:

| quest_type | Parameters (grenzen) | Gemeten met |
| :--- | :--- | :--- |
| `run_intervals` | `runs` 1–5, `seconds` 10–60 | `activity` = `run` |
| `stand_still` | `seconds` 10–120, optioneel `place_id` | `activity` = `still` (de plek pas na de PoC met GPS) |
| `be_outside` | `minutes` 5–60 | buiten-score |
| `go_to_place` | `place_id` verplicht, `radius_m` 5–30 (standaard 10) | GPS op de communicator: de kleinste `target_distance_m` in het rondje ≤ `radius_m` (sprint 6). Instructie "Ga naar {plek}. Volg het licht van je communicator.", beloning 10 |

## Relaties

| Van | Naar | Soort | Bij verwijderen |
| :--- | :--- | :--- | :--- |
| play_areas | places | één-op-veel | meeverwijderen |
| play_areas | yard_features | één-op-veel | meeverwijderen |
| play_areas | aerial_photos | één-op-veel | meeverwijderen (ook het bestand) |
| aerial_photos | yard_features | één-op-veel | loskoppelen (`aerial_photo_id` leeg) |
| places | quests | één-op-veel | loskoppelen (`place_id` leeg) |
| players | devices | één-op-veel (in de PoC één) | loskoppelen (`player_id` leeg, `mode` terug naar `unlinked`) |
| players | guardians, messages, meters, quests | één-op-veel | meeverwijderen |
| players | chapters | één-op-veel | meeverwijderen |
| chapters | quests | één-op-één (optioneel) | loskoppelen |
| quests | quests (`parent_quest_id`) | één-op-veel | loskoppelen |
| quests | outings | één-op-veel | loskoppelen |
| log_sessions | outings | één-op-veel | loskoppelen (`log_session_id` leeg) |
| devices | log_sessions | één-op-veel | meeverwijderen |
| log_sessions | log_chunks | één-op-veel | meeverwijderen |
| devices | outings | één-op-veel | meeverwijderen |
| outings | outing_results | één-op-één | meeverwijderen |
| devices | raw_recordings | één-op-veel | meeverwijderen |
| devices | sensor_minutes | één-op-veel | meeverwijderen |
| players | game_events | één-op-veel | meeverwijderen |
| quests, outings, messages | game_events | één-op-veel | loskoppelen |

## Bewaren

- **Geen tijdgrens (besluit 2026-11-14):** `log_chunks` en `telemetry` blijven bewaard; `LOG_KEEP_DAYS` en `TELEMETRY_KEEP_DAYS` krijgen als standaard `0` (nooit opruimen) en blijven instelbaar. Tot die wijziging: na 30 dagen opgeruimd. `log_sessions`, de rondjes, `sensor_minutes` en `game_events` blijven altijd.
- `outings`, `outing_results`, `chapters`, `quests`, `messages` en de stand van speler, wachters en meters blijven bewaard.

## Historie

Geen wijzigingslog: er is één beheerder.
