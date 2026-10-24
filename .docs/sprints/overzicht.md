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

De hardware is nog niet gekozen (todo `.todos/firmware/hardware-onderdelen-kiezen.md`). Sprints 1 tot en met 3 werken daarom met de simulator (`tools/simulate_device.py`) en de firmware op het huidige bord, zonder echte sensoren. Sprint 4 begint pas als de hardware er is. Hij hangt alleen af van plak 1 en 7 en mag naar voren als de hardware eerder binnen is: rennen herkennen is het grootste risico van de PoC.

## [ ] Sprint 1: [`sprint-1-basis-speelveld`](sprint-1-basis-speelveld/bouwplan.md)

- [ ] **1. Basis:** de app heeft zijn eigen uitstraling en navigatie en staat achter een wachtwoord.
  - Entiteiten: geen
  - Endpoints: `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`; alle bestaande endpoints en de WebSocket achter het cookie
  - Schermen: #1 Inloggen; de bovenbalk met het beheermenu (zie `07-navigatie-en-uitstraling.md`); de design tokens, Cinzel en Nunito, het donkere thema, `design-rules.md` en `design-guard.json` (skill `design-system`)
  - Berichten: geen
  - Firmware: geen
- [ ] **2. Speelveld tekenen:** de beheerder zoekt zijn adres op en tekent de grens van het speelveld op de kaart.
  - Entiteiten: `play_areas`
  - Endpoints: `GET /play-area`, `PUT /play-area`; Nominatim voor het zoeken van een adres
  - Schermen: #5 Speelveld (kaart en grens)
  - Berichten: geen
  - Firmware: geen
- [ ] **3. Plekken in het speelveld:** de beheerder haalt plekken op uit OpenStreetMap en beheert ze, zodat een quest ze kan gebruiken. Hiermee is succescriterium 1 gehaald.
  - Entiteiten: `places`
  - Endpoints: `POST /play-area/places/fetch-osm` (Overpass), `POST /play-area/places`, `PATCH`/`DELETE /play-area/places/{id}`
  - Schermen: #5 Speelveld (plekken op de kaart en in de lijst)
  - Berichten: geen
  - Firmware: geen

## [ ] Sprint 2: `sprint-2-verhaal`

- [ ] **4. Eerste hoofdstuk:** met één klik schrijft Claude een hoofdstuk met een geldige quest uit de catalogus. Hiermee is succescriterium 2 gehaald.
  - Entiteiten: `players`, `chapters`, `quests`; de questcatalogus in de code (`run_intervals`, `stand_still`, `be_outside`)
  - Endpoints: `GET`/`PUT /player`, `GET /chapters`, `POST /chapters` (Claude API met structured output, controle tegen de catalogus, hooguit twee nieuwe pogingen), `GET /quest-types`
  - Schermen: #2 Avontuur (standen "geen quest" en "quest open"), #8 Instellingen
  - Berichten: geen
  - Firmware: geen
- [ ] **5. Verhaal teruglezen:** de speler leest eerdere hoofdstukken terug.
  - Entiteiten: geen nieuwe
  - Endpoints: `GET /chapters/{id}`
  - Schermen: #3 Verhaal, #4 Hoofdstuk
  - Berichten: geen
  - Firmware: geen
- [ ] **6. Quest naar de controller:** de speler stuurt de quest naar de controller, die hem bewaart en bevestigt.
  - Entiteiten: `quests.status` (`open` → `sent`), `quests.command_id`
  - Endpoints: `POST /quests/{id}/send`; het WebSocket-bericht `quest`
  - Schermen: #2 Avontuur (knop "Stuur naar controller", stand "Ga naar buiten!")
  - Berichten: commando `start_quest`
  - Firmware: de handler voor `start_quest` (de quest bewaren in NVS, een dubbel commando-id negeren) en de led-stand "quest bezig"

## [ ] Sprint 3: `sprint-3-rondjes`

- [ ] **7. Rondje synchroniseren:** na een rondje buiten stuurt de controller (of de simulator) zijn log in stukken naar de backend, zonder dat er iets verloren gaat of dubbel binnenkomt.
  - Entiteiten: `outings`, `outing_chunks`
  - Endpoints: `GET /outings`; het WebSocket-bericht `outing`; via MQTT de ontvangst en bevestiging van de logstukken
  - Schermen: #6 Rondjes; #2 Avontuur (stand "Wachten op controller…")
  - Berichten: nieuw bericht met een logstuk (`session_id`, `seq`, regels), een bevestiging van de backend, `battery_pct` in de telemetrie, de foutcode `storage_full`
  - Firmware: stand-alone loggen naar flash (een rondje begint als de wifi wegvalt), het log in stukken versturen bij terugkomst, alleen bevestigde stukken wissen; de simulator speelt een heel rondje na met nepdata
- [ ] **8. Tijd buiten berekenen:** de backend berekent uit de buiten-signalen en het weer hoelang de speler buiten was.
  - Entiteiten: `outing_results`
  - Endpoints: `GET /outings/{id}` (met de tijdlijn), `POST /outings/{id}/evaluate`; Open-Meteo voor het weer
  - Schermen: #7 Rondje (resultaat, tijdlijn per minuut)
  - Berichten: geen nieuwe (de buiten-signalen zitten in de logstukken van plak 7)
  - Firmware: geen
- [ ] **9. Quest beoordelen:** de backend beoordeelt het rondje tegen de quest, en de speler ziet of hij hem heeft gehaald.
  - Entiteiten: `quests.status` (`sent` → `completed`/`failed`), `outing_results.passed` en `details`
  - Endpoints: beoordeling na `evaluate`; `POST /quests/{id}/send` opnieuw na `failed`
  - Schermen: #2 Avontuur (standen "gehaald" met "Volgend hoofdstuk" en "niet gehaald" met "Opnieuw proberen"), #4 Hoofdstuk (pogingen)
  - Berichten: geen
  - Firmware: geen

## [ ] Sprint 4: `sprint-4-sensoren`

Begint pas als de hardware gekozen en binnen is.

- [ ] **10. Kalibratie:** de beheerder neemt ruwe beweging op met een label en downloadt die als CSV, om de drempels voor rennen af te stellen.
  - Entiteiten: `raw_recordings`
  - Endpoints: `POST`/`GET /devices/{device_id}/recordings` (met `?format=csv`)
  - Schermen: #9 Apparaten (tab Kalibratie, met een grafiek)
  - Berichten: commando `record_raw` (`seconds` 10–60), bericht met ruwe IMU-data, foutcode `sensor_unavailable`
  - Firmware: de IMU-driver (I2C) en een opname op 50 Hz
- [ ] **11. Rennen herkennen:** de controller deelt elke seconde in als stil, lopen of rennen. Getest met 10 proefrondjes (succescriterium 4).
  - Entiteiten: geen nieuwe
  - Endpoints: geen nieuwe
  - Schermen: #7 Rondje (renstukken uit echte data)
  - Berichten: `activity` in de logstukken uit de echte IMU in plaats van nepdata
  - Firmware: de indeling van de activiteit met drempels uit de kalibratie, met native tests op opgenomen data
- [ ] **12. Echte buiten-signalen:** de controller meet licht, GPS-satellieten, temperatuur, vocht en de batterij. Getest met echte rondjes (succescriterium 3).
  - Entiteiten: geen nieuwe
  - Endpoints: geen nieuwe
  - Schermen: #7 Rondje (buiten-score uit echte data)
  - Berichten: `lux`, `uv_index`, `gps_sats`, `temp_c`, `humidity`, `wifi_rssi` en `battery_pct` uit echte sensoren
  - Firmware: drivers voor licht/UV (I2C), GPS (UART), temperatuur/vocht (I2C) en de batterijspanning; het bord in `platformio.ini` volgens de hardwarekeuze
