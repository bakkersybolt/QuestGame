# Sprintoverzicht

De eerste versie (de proof-of-concept) in sprints. Een plak is één functie die van database tot scherm werkt en die de gebruiker kan uitproberen. Het ontwerp staat in [`.docs/ontwerp/`](../ontwerp/README.md).

Elke sprint krijgt een eigen map in deze map, aangemaakt bij het voorbereiden met `/sprint-plan`:

```text
sprint-<nr>-<onderwerp>/
  bouwplan.md                   # fases, besluiten, "Stand na fase N"
  verslag-fase-<n>-<titel>.md   # wat er per fase gebeurde
  verslag-sprint.md             # resultaat en evaluatie van de werkwijze
```

Vink een plak af als hij gebouwd en getest is, en een sprint als hij op `main` staat. De link naar de sprintmap komt bij de kop zodra de sprint is voorbereid.

De testhardware is gekozen: een DFRobot FireBeetle 2 ESP32-S3-U met losse modules (`.docs/hardware/design-docs/componenten.md`). Sprint 4 brengt de communicatie op dat bord aan de praat, nog zonder sensoren. Sprints 5 en 6 werken met de simulator (`tools/simulate_device.py`) en nepdata. Sprint 7 sluit de sensoren aan. Hij hangt alleen af van plak 1, 10 en 16 en mag naar voren als de modules eerder binnen zijn: rennen herkennen is het grootste risico van de PoC.

## [x] Sprint 1: [`sprint-1-basis-speelveld`](sprint-1-basis-speelveld/bouwplan.md)

- [x] **1. Basis:** de app heeft zijn eigen uitstraling en navigatie en staat achter een wachtwoord.
  - Entiteiten: geen
  - Endpoints: `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`; alle bestaande endpoints en de WebSocket achter het cookie
  - Schermen: #1 Inloggen; de bovenbalk met het beheermenu (zie `07-navigatie-en-uitstraling.md`); de design tokens, Cinzel en Nunito, het donkere thema, `design-rules.md` en `design-guard.json` (skill `design-system`)
  - Berichten: geen
  - Firmware: geen
- [x] **2. Speelveld tekenen:** de beheerder zoekt zijn adres op en tekent de grens van het speelveld op de kaart.
  - Entiteiten: `play_areas`
  - Endpoints: `GET /play-area`, `PUT /play-area`; Nominatim voor het zoeken van een adres
  - Schermen: #5 Speelveld (kaart en grens)
  - Berichten: geen
  - Firmware: geen
- [x] **3. Plekken in het speelveld:** de beheerder haalt plekken op uit OpenStreetMap en beheert ze, zodat een quest ze kan gebruiken. Hiermee is succescriterium 1 gehaald.
  - Entiteiten: `places`
  - Endpoints: `POST /play-area/places/fetch-osm` (Overpass), `POST /play-area/places`, `PATCH`/`DELETE /play-area/places/{id}`
  - Schermen: #5 Speelveld (plekken op de kaart en in de lijst)
  - Berichten: geen
  - Firmware: geen

## [x] Sprint 2: [`sprint-2-speelveld-kaart`](sprint-2-speelveld-kaart/bouwplan.md)

Speelveld 2.0: de manier van kaart maken uit de brainstorm (`.docs/game-design/brainstorm/map-creator/`), in de app. Stroom A in `02-gebruikers-en-stromen.md`.

- [x] **4. Grenzen en basis:** de beheerder zoekt zijn adres (PDOK), zet de basis, tekent de veelhoek (harde spelgrens) en stelt de cirkel in (straal en waarschuwingsmarge).
  - Entiteiten: `play_areas` (`address`, `base_lat`/`base_lon`, `radius_m`, `warning_margin_m`); Alembic-baseline
  - Endpoints: `PUT /play-area` (uitgebreid), `GET /play-area/geocode` (PDOK, reserve Nominatim)
  - Schermen: #5 Speelveld, stap 1 Grenzen
  - Berichten: geen
  - Firmware: geen
- [x] **5. OSM-laag en aanpasbare doelen:** "Voorstel maken" haalt de OSM-laag op, vindt het basisgebouw en stelt hooguit 20 doelen voor binnen de veelhoek; de beheerder versleept, hernoemt, wijzigt en verwijdert doelen.
  - Entiteiten: `play_areas.map_layers`, `osm_fetched_at`; `places` (`user_edited`, `dismissed`, meer `PlaceKind`s)
  - Endpoints: `POST /play-area/map/refresh` (vervangt `fetch-osm`), `PATCH`/`DELETE /play-area/places/{id}` (uitgebreid)
  - Schermen: #5 Speelveld, stap 3 Doelen
  - Berichten: geen
  - Firmware: geen
- [x] **6. Erf intekenen:** op de PDOK-luchtfoto zet de beheerder onderdelen uit een vast palet en verschuift of vervormt ze vrij.
  - Entiteiten: `yard_features`
  - Endpoints: `GET`/`POST`/`PATCH`/`DELETE /play-area/yard-features`
  - Schermen: #5 Speelveld, stap 2 Erf
  - Berichten: geen
  - Firmware: geen
- [x] **7. Game-map:** de app tekent de schetskaart en levert `playfield.json`.
  - Entiteiten: geen nieuwe
  - Endpoints: `GET /play-area/map.svg`, `GET /play-area/playfield.json`
  - Schermen: #5 Speelveld, stap 4 Kaart
  - Berichten: geen
  - Firmware: geen

## [ ] Sprint 3: [`sprint-3-luchtfoto-scan`](sprint-3-luchtfoto-scan/bouwplan.md) (voorlopig plan)

- [ ] **8. Eigen luchtfoto:** is de PDOK-luchtfoto niet bruikbaar, dan uploadt de beheerder een eigen luchtfoto en legt die op de goede plek; een PDOK-uitsnede kan ook als foto worden bewaard.
  - Entiteiten: `aerial_photos`; `UPLOAD_DIR` onder `/data`
  - Endpoints: `GET`/`POST /play-area/aerial-photos`, `POST /play-area/aerial-photos/pdok`, `GET .../{id}/image`, `PATCH`/`DELETE .../{id}`
  - Schermen: #5 Speelveld, stap 2 Erf (luchtfotolaag, uitlijnen)
  - Berichten: geen
  - Firmware: geen
- [ ] **9. AI-scan:** Claude scant een luchtfoto en stelt erf-onderdelen voor, die de beheerder aanpast, accepteert of weggooit.
  - Entiteiten: `yard_features.source` = `ai`, `aerial_photo_id`; `aerial_photos.scanned_at`
  - Endpoints: `POST /play-area/aerial-photos/{id}/scan`, `POST /play-area/yard-features/accept-suggestions`, `DELETE /play-area/yard-features/suggestions`; Claude API (vision, structured output)
  - Schermen: #5 Speelveld, stap 2 Erf (scannen, voorstellen beoordelen)
  - Berichten: geen
  - Firmware: geen

## [x] Sprint 4: [`sprint-4-communicatie`](sprint-4-communicatie/bouwplan.md)

De communicatie met de controller op de testhardware: de DFRobot FireBeetle 2 ESP32-S3-U (N16R8), zie `.docs/hardware/design-docs/componenten.md`. Nog zonder sensoren.

- [x] **10. Controller op de FireBeetle:** de firmware draait op de FireBeetle 2 ESP32-S3 (16 MB flash, 8 MB PSRAM), is via USB in te stellen, staat online in de app en reageert op `blink`.
  - Entiteiten: `devices.ip`, `devices.reset_reason`
  - Endpoints: `GET /devices/{id}` met `ip` en `reset_reason`; de broker-rechten van bestaande apparaten worden bij het opstarten bijgewerkt
  - Schermen: geen
  - Berichten: optionele velden `ip` en `reset_reason` in `info`
  - Firmware: bord, flash-indeling (2× 6 MB app, ~3,9 MB LittleFS), PSRAM, USB-CDC, led-pin
- [x] **11. Live data:** de beheerder ziet de controller een paar keer per seconde live in een grafiek, en meet met een ping de vertraging heen en terug.
  - Entiteiten: geen (live data wordt niet opgeslagen)
  - Endpoints: `GET /devices/{id}/commands` met `latency_ms`; het WebSocket-bericht `live`
  - Schermen: #9 Apparaten (tabs Overzicht en Live)
  - Berichten: commando's `ping` en `live` (`seconds`, `rate_hz`), topic `live`
  - Firmware: live-modus die vanzelf stopt, `ping`, tijd via NTP
- [x] **12. OTA met PlatformIO:** nieuwe firmware gaat zonder kabel vanaf de laptop naar de controller (`pio run -e ota -t upload`); start hij niet goed op, dan valt hij terug op de vorige versie.
  - Entiteiten: geen
  - Endpoints: geen
  - Schermen: #9 Apparaten (opstartreden, melding bij een rollback)
  - Berichten: geen nieuwe (`reset_reason` in `info`, plak 10)
  - Firmware: `ota_link` (ArduinoOTA met wachtwoord uit NVS), `boot_guard` (rollback), omgeving `ota` in `platformio.ini`

## [ ] Sprint 5: `sprint-5-verhaal`

- [ ] **13. Eerste hoofdstuk:** met één klik schrijft Claude een hoofdstuk met een geldige quest uit de catalogus. Hiermee is succescriterium 2 gehaald.
  - Entiteiten: `players`, `chapters`, `quests`; de questcatalogus in de code (`run_intervals`, `stand_still`, `be_outside`)
  - Endpoints: `GET`/`PUT /player`, `GET /chapters`, `POST /chapters` (Claude API met structured output, controle tegen de catalogus, hooguit twee nieuwe pogingen), `GET /quest-types`
  - Schermen: #2 Avontuur (standen "geen quest" en "quest open"), #8 Instellingen
  - Berichten: geen
  - Firmware: geen
- [ ] **14. Verhaal teruglezen:** de speler leest eerdere hoofdstukken terug.
  - Entiteiten: geen nieuwe
  - Endpoints: `GET /chapters/{id}`
  - Schermen: #3 Verhaal, #4 Hoofdstuk
  - Berichten: geen
  - Firmware: geen
- [ ] **15. Quest naar de controller:** de speler stuurt de quest naar de controller, die hem bewaart en bevestigt.
  - Entiteiten: `quests.status` (`open` → `sent`), `quests.command_id`
  - Endpoints: `POST /quests/{id}/send`; het WebSocket-bericht `quest`
  - Schermen: #2 Avontuur (knop "Stuur naar controller", stand "Ga naar buiten!")
  - Berichten: commando `start_quest`
  - Firmware: de handler voor `start_quest` (de quest bewaren in NVS, een dubbel commando-id negeren) en de led-stand "quest bezig"

## [ ] Sprint 6: `sprint-6-rondjes`

- [ ] **16. Rondje synchroniseren:** na een rondje buiten stuurt de controller (of de simulator) zijn log in stukken naar de backend, zonder dat er iets verloren gaat of dubbel binnenkomt.
  - Entiteiten: `outings`, `outing_chunks`
  - Endpoints: `GET /outings`; het WebSocket-bericht `outing`; via MQTT de ontvangst en bevestiging van de logstukken
  - Schermen: #6 Rondjes; #2 Avontuur (stand "Wachten op controller…")
  - Berichten: nieuw bericht met een logstuk (`session_id`, `seq`, regels), een bevestiging van de backend, `battery_pct` in de telemetrie, de foutcode `storage_full`
  - Firmware: stand-alone loggen naar flash (een rondje begint als de wifi wegvalt), het log in stukken versturen bij terugkomst, alleen bevestigde stukken wissen; de simulator speelt een heel rondje na met nepdata
- [ ] **17. Tijd buiten berekenen:** de backend berekent uit de buiten-signalen en het weer hoelang de speler buiten was.
  - Entiteiten: `outing_results`
  - Endpoints: `GET /outings/{id}` (met de tijdlijn), `POST /outings/{id}/evaluate`; Open-Meteo voor het weer
  - Schermen: #7 Rondje (resultaat, tijdlijn per minuut)
  - Berichten: geen nieuwe (de buiten-signalen zitten in de logstukken van plak 16)
  - Firmware: geen
- [ ] **18. Quest beoordelen:** de backend beoordeelt het rondje tegen de quest, en de speler ziet of hij hem heeft gehaald.
  - Entiteiten: `quests.status` (`sent` → `completed`/`failed`), `outing_results.passed` en `details`
  - Endpoints: beoordeling na `evaluate`; `POST /quests/{id}/send` opnieuw na `failed`
  - Schermen: #2 Avontuur (standen "gehaald" met "Volgend hoofdstuk" en "niet gehaald" met "Opnieuw proberen"), #4 Hoofdstuk (pogingen)
  - Berichten: geen
  - Firmware: geen

## [ ] Sprint 7: `sprint-7-sensoren`

Begint pas als de hardware gekozen en binnen is.

- [x] **22. Onderdelen zien** (gebouwd buiten de sprint, 2026-11-03, branch `feature/onderdelen-overzicht`): de beheerder ziet per onderdeel van de testset of het werkt, met de laatste meting, en test de led-ring en de speaker.
  - Entiteiten: `devices.components`, `devices.components_at` (migratie 0005)
  - Endpoints: `GET /devices/{id}` met `components`; het WebSocket-bericht `components`
  - Schermen: #9 Apparaten, tab Overzicht (blok Onderdelen)
  - Berichten: retained topic `components` (`ok`/`missing`/`error`/`unchecked` met `detail`), de sensorsleutels onder `measurements` in de telemetrie, commando's `test_led_ring` en `test_speaker`, foutcode `sensor_unavailable`
  - Firmware 0.3.0: `pins.h` volgens `aansluitschema.md`; drivers voor IMU (met stappenteller), kompas, SHT41, GPS (satellieten), MAX17048 (eigen I2C-bus), microfoonniveau, speaker, led-ring, microSD (alleen detectie), knop en keypad; de camera wordt alleen aangesproken. Plak 19–21 bouwen hierop verder: de drivers staan er, wat ontbreekt is de opname op 50 Hz, de indeling van de activiteit en het log van een rondje.

- [ ] **19. Kalibratie:** de beheerder neemt ruwe beweging op met een label en downloadt die als CSV, om de drempels voor rennen af te stellen.
  - Entiteiten: `raw_recordings`
  - Endpoints: `POST`/`GET /devices/{device_id}/recordings` (met `?format=csv`)
  - Schermen: #9 Apparaten (tab Kalibratie, met een grafiek)
  - Berichten: commando `record_raw` (`seconds` 10–60), bericht met ruwe IMU-data, foutcode `sensor_unavailable`
  - Firmware: de IMU-driver (I2C) en een opname op 50 Hz
- [ ] **20. Rennen herkennen:** de controller deelt elke seconde in als stil, lopen of rennen. Getest met 10 proefrondjes (succescriterium 4).
  - Entiteiten: geen nieuwe
  - Endpoints: geen nieuwe
  - Schermen: #7 Rondje (renstukken uit echte data)
  - Berichten: `activity` in de logstukken uit de echte IMU in plaats van nepdata
  - Firmware: de indeling van de activiteit met drempels uit de kalibratie, met native tests op opgenomen data
- [ ] **21. Echte buiten-signalen:** de controller meet licht, GPS-satellieten, temperatuur, vocht en de batterij. Getest met echte rondjes (succescriterium 3).
  - Entiteiten: geen nieuwe
  - Endpoints: geen nieuwe
  - Schermen: #7 Rondje (buiten-score uit echte data)
  - Berichten: `lux`, `uv_index`, `gps_sats`, `temp_c`, `humidity`, `wifi_rssi` en `battery_pct` uit echte sensoren
  - Firmware: drivers voor licht/UV (I2C), GPS (UART), temperatuur/vocht (I2C) en de batterijspanning; het bord in `platformio.ini` volgens de hardwarekeuze
