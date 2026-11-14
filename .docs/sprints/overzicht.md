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

De testhardware is gekozen: een DFRobot FireBeetle 2 ESP32-S3-U met losse modules (`.docs/hardware/design-docs/componenten.md`). Sprint 4 brengt de communicatie op dat bord aan de praat, nog zonder sensoren. Sprints 5 en 6 bouwen de onboarding (herzien 2026-11-07) en werken met de simulator (`tools/simulate_device.py`) en nepdata. Sprint 7 sluit de sensoren aan. Hij hangt alleen af van plak 1, 10 en 27 en mag naar voren: rennen herkennen is het grootste risico van de PoC. Daarna volgen het verhaal met Claude (sprint 8) en de luchtfoto (sprint 3).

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

## [x] Sprint 5: [`sprint-5-onboarding`](sprint-5-onboarding/bouwplan.md)

Herzien op 2026-11-07 na het onboardingbesluit (`.docs/game-design/brainstorm/onboarding/besluit.md`) en de mockups in het canvas "Onboarding schermen". De eerdere plakken 13–15 (hoofdstuk, teruglezen, quest naar de controller) zijn vervangen; het verhaal met Claude komt in sprint 8. Elke plak eerst met de simulator, dan in de firmware; de gebruiker test op het apparaat.

- [x] **23. Communicator verbinden:** het kind scant de QR-code, tikt de code van 4 cijfers en de communicator is gekoppeld; de kop gaat van rood knipperen naar rustig grijs.
  - Entiteiten: `devices.login_code`, `devices.player_id`, `devices.mode`; `players.comm_energy`, `buddy_element`, `onboarded_at`
  - Endpoints: `POST /auth/player-login` (rol in het cookie, rem per communicator), `GET /auth/me` met rol, 403 voor de speler buiten zijn endpoints; `PUT /devices/{id}/login-code`, `POST /devices/{id}/unlink`, `POST /player/reset-onboarding`; `provision_device.py --code`
  - Schermen: #10 Communicator verbinden; #9 Apparaten (blok Koppeling); #8 Instellingen ("Onboarding opnieuw starten"); `/` zonder cookie ("Scan de QR-code")
  - Berichten: retained topic `mode` (`unlinked`, `low_energy`, `connected`)
  - Firmware: `mode` ontvangen en in NVS bewaren; de kop (led-ring) rood knipperend of grijs met gouden randje
- [x] **24. Controlescherm:** na het koppelen ziet het kind het wachtersnet met vier offline wachters, de meters, 5% energie en de eerste opdracht "Laad op door buiten te rennen".
  - Entiteiten: `guardians`, `meters`, `messages`, `quests` (los van hoofdstukken, `source` `onboarding`, `energy_reward`); de questcatalogus in de code
  - Endpoints: `GET /console`, `POST /messages/{id}/read`; WebSocket `/console/stream`
  - Schermen: #2 Controlescherm (standen "eerste opdracht" en "op pad")
  - Berichten: geen nieuwe (de meterwaarden komen uit de bestaande telemetrie)
  - Firmware: geen
- [x] **25. Computerstem:** de communicator zegt "Niet verbonden. Log in." bij aanzetten en "Verbonden. Energie laag." na het koppelen.
  - Entiteiten: geen
  - Endpoints: geen nieuwe (de communicator spreekt zelf bij een wisseling van `mode`; `play_phrase` is voor beheer en tests)
  - Schermen: geen
  - Berichten: commando `play_phrase` met de lijst zinnen in het contract, foutcode `not_found`
  - Firmware: WAV-bestanden in LittleFS afspelen via de MAX98357; een upload van het bestandssysteem (USB en OTA); `tools/make_phrases.py` maakt de bestanden; de simulator meldt de zin als logregel
- [x] **26. Kaart voor de speler:** het kind bekijkt zijn erf in kleur met de plekken en het grauwe laatste beeld uit Overzij.
  - Entiteiten: geen nieuwe
  - Endpoints: `GET /player-map`; `GET /play-area/map.svg` ook voor de speler
  - Schermen: #11 Kaart van het erf
  - Berichten: geen
  - Firmware: geen

## [x] Sprint 5b: [`sprint-5b-kompas`](sprint-5b-kompas/bouwplan.md) (tussensprint)

Tussensprint (2026-11-07): de led-ring als kompasnaald. Een eerste antwoord op de open vraag `kompas-op-communicator.md`.

- [x] **30. Kompas wijst het noorden:** de beheerder zet de kompasstand op "noorden" en kalibreert het kompas; de led die naar het noorden wijst licht op, ook als de communicator schuin wordt gehouden.
  - Entiteiten: `devices.compass_mode` (migratie 0007)
  - Endpoints: `PUT /devices/{id}/compass`; `DeviceRead.compass`
  - Schermen: #9 Apparaten, tab Overzicht (kaart Kompas)
  - Berichten: retained topic `compass`, commando `calibrate_compass`; `heading_deg` gekalibreerd en kantelgecorrigeerd
  - Firmware 0.6.0: `lib/compass` (kalibratie, kantelcorrectie, ringpatroon), kalibratie in NVS, voorrang op de ring
- [x] **31. Kompas wijst naar het doel:** een open quest met een plek (testopdracht `go_to_place` vanaf #9) laat de ring naar die plek wijzen, ook zonder wifi; binnen de straal pulseert de ring groen en de app toont de afstand.
  - Entiteiten: `quests.status` `cancelled`, `quests.source` `test`, questtype `go_to_place`
  - Endpoints: `POST`/`DELETE /player/test-quest`
  - Schermen: #9 Apparaten (testopdracht, koers en afstand)
  - Berichten: `compass` met `target` (`lat_e6`, `lon_e6`, `radius_m`); metingen `target_distance_m`, `target_bearing_deg`
  - Firmware: GPS-positie alleen in het geheugen, peiling en afstand, het bericht in NVS

## [x] Sprint 6: [`sprint-6-buiten-energie`](sprint-6-buiten-energie/bouwplan.md)

Vervangt de eerdere plakken 16–18. De communicator logt continu; de backend leidt de buiten-periodes af en zet ze om in energie. Na deze sprint is de onboarding (stap 1–9 uit het besluit) van begin tot eind te spelen, met de simulator. Hardwarestop gedaan (2026-11-14): het rondje werkt, maar het was niet inzichtelijk genoeg wat er precies geregistreerd werd; daarvoor is sprint 6b opgezet.

- [x] **27. Continu log synchroniseren:** de communicator (of de simulator) logt zolang hij aanstaat en stuurt het log in stukken zodra er wifi is, zonder dat er iets verloren gaat of dubbel binnenkomt.
  - Entiteiten: `log_sessions`, `log_chunks`
  - Endpoints: via MQTT de ontvangst en bevestiging van de logstukken
  - Schermen: #2 (stand "Wachten op de communicator…")
  - Berichten: nieuw bericht met een logstuk (`session_id` per opstart, `seq`, regels met `activity`, `steps` en buiten-signalen), een bevestiging van de backend, `battery_pct` in het log, de foutcode `storage_full`
  - Firmware: continu loggen naar flash, in stukken versturen bij wifi, alleen bevestigde stukken wissen; de simulator speelt een middag na met nepdata (binnen, buiten rennen, terug)
- [x] **28. Buiten-periodes:** de backend knipt de buiten-periodes uit het log en berekent de tijd buiten, de stappen en de renstukken.
  - Entiteiten: `outings` (afgeleid), `outing_results`
  - Endpoints: `GET /outings`, `GET /outings/{id}` (met de tijdlijn), `POST /outings/{id}/evaluate`; Open-Meteo voor het weer
  - Schermen: #6 Rondjes, #7 Rondje
  - Berichten: geen nieuwe
  - Firmware: geen
- [x] **29. Energie en eerste contact:** de opdracht wordt beoordeeld, de energie stijgt naar rato, en bij 35% meldt Wian zich met een half bericht terwijl de kop lavendel flitst.
  - Entiteiten: `quests.status` (`completed`/`partial`), vervolgopdrachten (`parent_quest_id`), `outing_results.energy_gained`, `guardians.revealed_at`, het vaste bericht `onboarding_first_contact`
  - Endpoints: beoordeling na het afsluiten van een periode; de WebSocket meldt `console` en `message`
  - Schermen: #2 (standen "deels gehaald" en "eerste contact")
  - Berichten: commando `signal` (`pattern` `contact`, `color`)
  - Firmware: het lichtpatroon `contact` in de kop

## [x] Sprint 6b: [`sprint-6b-metingen`](sprint-6b-metingen/bouwplan.md) (tussensprint)

Besluit 2026-11-14 ([`../ontwerp/09-metingen.md`](../ontwerp/09-metingen.md), schets [`../ontwerp/schetsen/metingen.html`](../ontwerp/schetsen/metingen.html)). Eén beheerpagina #12 Metingen: sensoren, afgeleide waarden en spel op één tijdas, en de spelinstellingen bijstellen. Hangt af van sprint 6 (log, rondjes, energie). Plak 32–35 kunnen vóór sprint 7, met de simulator; plak 36 wacht op plak 20 (rennen herkennen).

- [x] **32. Spelgebeurtenissen en geen tijdgrens:** elke wijziging van energie, opdracht, bericht, onthulling en kopstand wordt met tijd vastgelegd, en het log en de metingen blijven bewaard.
  - Entiteiten: `game_events` (met overzetten van bestaande data), `sensor_minutes` (bijgewerkt bij elk logstuk, opnieuw op te bouwen); standaard `LOG_KEEP_DAYS` en `TELEMETRY_KEEP_DAYS` = 0
  - Endpoints: geen nieuwe; WebSocket-bericht `game_event`
  - Schermen: geen
  - Berichten: geen
  - Firmware: geen
- [x] **33. Tijdlijn:** de beheerder ziet op #12 de tegels "Nu" en de tijdlijn met de lagen Sensoren, Afgeleid en Spel op één tijdas, met de kolom Hierna, hover, periodes en live bijwerken.
  - Entiteiten: geen nieuwe
  - Endpoints: `GET /metrics/now`, `GET /metrics/timeline`
  - Schermen: #12 Metingen (menu Beheer)
  - Berichten: geen
  - Firmware: geen
- [x] **34. Spelinstellingen in versies:** de vaste waarden uit de code (buiten-score, rondjes, renstukken, energie en de reeks "verder opladen") komen uit de actieve versie van de instellingen; elk resultaat onthoudt zijn versie.
  - Entiteiten: `game_settings`, `outing_results.settings_version`; `OUTING_CLOSE_INDOOR_MINUTES` wordt een spelinstelling
  - Endpoints: `GET /settings/game`, `GET /settings/game/versions`, `PUT /settings/game`, `POST /settings/game/versions/{version}/restore`
  - Schermen: #12, tab Instellingen (zonder proefberekening)
  - Berichten: geen
  - Firmware: geen
- [x] **35. Proefberekening en alles herberekenen:** de beheerder probeert nieuwe waarden op alle rondjes, ziet oud tegenover nieuw (ook als stippellijn in de tijdlijn) en past ze toe op nieuwe of op alle rondjes.
  - Entiteiten: geen nieuwe
  - Endpoints: `POST /settings/game/preview`, `PUT /settings/game` met `recalculate: "all"`
  - Schermen: #12, tab Instellingen en tijdlijn
  - Berichten: geen
  - Firmware: geen
- [ ] **36. Drempels voor rennen naar de communicator** (na plak 20): de stappentempo's of kalibratiedrempels zijn spelinstellingen en gaan naar de communicator.
  - Entiteiten: geen nieuwe (instellingen in `game_settings`)
  - Endpoints: geen nieuwe
  - Schermen: #12, tab Instellingen (groep "Rennen herkennen")
  - Berichten: retained topic `settings` (versie en drempels); `settings_version` in het logstuk (skill `device-koppeling`)
  - Firmware: drempels uit NVS in `lib/activity`, bijwerken bij een nieuw `settings`-bericht, ook zonder wifi geldig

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
- [ ] **20. Rennen herkennen:** de controller deelt elke seconde in als stil, lopen of rennen, en telt de stappen. Getest met 10 proefrondjes (succescriterium 4).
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

## [ ] Sprint 8: `sprint-8-verhaal` (voorlopig)

Na de onboarding: het verhaal met Claude, in de vorm van berichten van wachters op het controlescherm. Wordt uitgewerkt in een volgende ontwerpronde; de eerdere plakken 13 (hoofdstuk door Claude) en 14 (teruglezen) zijn het vertrekpunt.
