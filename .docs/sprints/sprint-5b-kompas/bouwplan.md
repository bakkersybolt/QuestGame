# Sprint 5b – Kompas op de led-ring: bouwplan

Overdrachtsdocument voor de fases van tussensprint 5b. De sprint wordt uitgevoerd door een leider-agent die de fases
aan subagents geeft (skill `sprint-plan`, mode 4). Start met: *"/sprint-plan uitvoeren sprint 5b"*.

Plakken uit [`overzicht.md`](../overzicht.md): 30 Kompas wijst het noorden, 31 Kompas wijst naar het doel. Verslagen
per fase en van de sprint staan in deze map (`verslag-fase-<n>-<titel>.md`, `verslag-sprint.md`).

## Doel van de sprint

De led-ring van de communicator werkt als kompasnaald. In de stand **noorden** licht de led op die naar het noorden
wijst. In de stand **doel van de quest** licht de led op die naar de plek van de open quest van de speler wijst; ben je
binnen de aankomststraal, dan pulseert de ring groen. De beheerder kiest de stand, kalibreert het kompas en geeft een
testopdracht "Ga naar …" vanaf #9 Apparaten. De app toont de koers en de afstand tot het doel.

**Klaar als**: de beheerder geeft op #9 een testopdracht naar een plek. De communicator (of de simulator) krijgt het
doel, wijst ernaartoe, ook zonder wifi, en de app toont de afstand. Met de simulator in een e2e-test, en buiten op de
FireBeetle (hardwarestop). In de stand noorden klopt de ring met het kompas van een telefoon, ook als je de
communicator schuin houdt.

## Huidige situatie

- **Kompas:** LIS3MDL op I2C-bus A (0x1C), op hetzelfde bordje (ADA-5543) als de LSM6DS3TR-C. Gelezen in
  `firmware/src/sensors.cpp` (`startCompass`, regel ~215): `atan2f(m.magnetic.y, m.magnetic.x)` zonder kalibratie,
  kantelcorrectie of afwijking van het noorden. De meting `heading_deg` ("nog niet gekalibreerd") gaat mee in de
  telemetrie en de live-stream (`FAST_MS` = 200 ms).
- **GPS:** `sensors.cpp` leest via I2C alleen het aantal satellieten (`readGps`, `I2C_USE_STAR`); de NMEA-zinnen worden
  ontdaan van de positie (`firmware/lib/nmea/`). Privacyregel: `.docs/ontwerp/08-randvoorwaarden-en-scope.md` regel 28
  ("de controller logt geen posities"). De bibliotheek `DFRobot_GNSS` 1.0.0 heeft `getLat()`/`getLon()`.
- **Led-ring:** `firmware/src/led_ring.{h,cpp}`: 8× SK6812, helderheid 20 % (GPS-test 40 %), voorrang: ringtest >
  satelliettest > kop (`paintHead`). De kop (`firmware/src/head.{h,cpp}`) toont de `mode` (retained topic `mode`, in
  NVS via `config_store`). Het pure patroon van de satelliettest staat in `firmware/lib/gps_test/` met native tests in
  `firmware/test/test_gps_test/`: het voorbeeld voor `lib/compass`.
- **Contract** (`contract/messages.json`, versie 1): topics `telemetry`, `status`, `info`, `log`, `ack`, `cmd`, `live`,
  `components`, `diag`, `mode`; commando's `blink`, `ping`, `live`, `test_led_ring`, `test_speaker`, `test_gps`, `diag`,
  `play_phrase`. Argumenttypes alleen `int` en `string`. Gegenereerd: `backend/app/iot/contract.py`,
  `firmware/lib/contract/`.
- **Backend:** `devices.mode` wordt retained gepubliceerd door `publish_mode` en na elke verbinding opnieuw
  (`backend/app/iot/service.py`); ACL's in `backend/app/iot/dynsec.py`. Quests: `backend/app/models/quest.py`
  (`place_id` bestaat al; statussen `open`/`completed`/`partial`, hooguit één `open`), catalogus in
  `backend/app/services/quest_catalog.py` (`run_intervals`, `stand_still`, `be_outside`). Koppelen, ontkoppelen en
  reset in `backend/app/services/onboarding.py`. Laatste migratie: `0006_onboarding`.
- **Frontend:** #9 `frontend/src/views/devices/DeviceDetailView.vue` met tabs Overzicht/Live/Debug; kaarten in
  `frontend/src/components/devices/` (tests in `__tests__/*.spec.ts`). Geen shadcn `select` in `components/ui/`.
- **Tools:** `tools/simulate_device.py` (kent `mode`, alle commando's), `tools/watch_device.py` (meekijken op MQTT).
- Gerelateerde todo's en open vragen:
  - `.docs/open-vragen/kompas-op-communicator.md` (deze sprint is een eerste antwoord, optie 1 en 2 deels; het
    spelgebruik blijft open voor de game-designer)
  - `.todos/contract/speelveldgrens-naar-controller.md` (zelfde patroon: retained bericht + GPS op het apparaat; blijft
    voor later)

## Gewenste situatie

- **Flow:** beheer-flow op #9: stand kiezen, kalibreren, testopdracht geven of stoppen. De speler ziet de testopdracht
  als open opdracht op #2 (de bestaande weergave van de open quest). Gehaald/niet gehaald beoordelen is sprint 6.
- **Regels:**
  - Ring in de stand `north`: ijsblauwe led(s) in de richting van het geografische noorden.
  - Ring in de stand `target`: gouden led(s) in de richting van het doel; geen GPS-fix → zwak gouden licht dat
    rondloopt; binnen `radius_m` → de hele ring pulseert groen.
  - De richting valt meestal tussen twee leds in; de helderheid wordt over die twee verdeeld (8 leds = 45° per led).
  - Voorrang op de ring: ringtest/satelliettest > `unlinked` (rood knipperen) > kompas > kop.
  - De positie wordt alleen in het geheugen van de communicator gebruikt; alleen afstand en peiling naar het doel
    gaan naar de backend.
- **Datamodel:** `devices.compass_mode`; queststatus `cancelled`; questbron `test`; questtype `go_to_place`.
- **UI:** #9 Apparaten, tab Overzicht: kaart "Kompas".

## Buiten scope

- Gehaald/niet gehaald voor `go_to_place` en energie (sprint 6, plak 28/29).
- Quests met een doel uit het verhaal (sprint 8).
- De speelveldgrens en waarschuwing op het apparaat (todo `speelveldgrens-naar-controller.md`).
- De duimknop als schakelaar tussen standen (open vraag `knop-op-controller.md`).
- Een kompasweergave voor het kind op #2/#11.

## Werkafspraken (gelden voor elke fase)

- Lees eerst `CLAUDE.md` en `.claude/rules/*.md`. **Alle code in het Engels** (identifiers, enums, comments,
  commits); alleen teksten voor de gebruiker in het Nederlands. Geen `any`, geen suppressies zonder toelichting.
- Problemen buiten de scope gaan als todo in `.todos/` (skill `todo-beheer`). Onduidelijkheden die een besluit
  vragen gaan in `.docs/open-vragen/` (skill `open-vragen`).
- **Projectbestanden:** wijzig `.claude/` (rules, skills, hooks), `CLAUDE.md` en deze werkafspraken niet; stel een
  wijziging voor in je rapport.
- **Git:** de sprint draait op `sprint/5b-kompas`, vanaf `main`. Parallelle tracks werken in een eigen worktree op
  `sprint-5b/fase-<n>-<track>` en committen alleen daar. Alleen de leider merget. Pushen alleen na akkoord van de
  gebruiker, aan het eind van de sprint. Engelse conventional commits met de Co-Authored-By-regel. Noem bestanden bij
  naam bij `git add`/`git commit`; nooit `git add -A`, `git add .` of een kale `git commit`.
- **Bestandseigendom:** een parallelle track wijzigt alleen de bestanden in zijn eigendomslijst. Gedeelde bestanden
  worden alleen in fundament of integratie gewijzigd:
  - modellen, migraties, `backend/app/models/__init__.py`, `backend/app/api/v1/router.py`, `backend/app/api/deps.py`,
    `backend/app/schemas/*.py`, `backend/app/services/quest_catalog.py`, `backend/tests/factories.py`,
    `backend/tests/conftest.py`, `backend/tests/test_roles.py`;
  - `contract/messages.json`, `backend/app/iot/contract.py`, `backend/app/iot/dynsec.py`, `backend/tests/test_contract.py`,
    `firmware/lib/contract/**`, `firmware/test/test_contract/**`;
  - `frontend/src/router/routes.ts`, `frontend/src/types/schema.d.ts`, `frontend/src/test/**`,
    `frontend/src/components/ui/**`, `frontend/package.json`;
  - `docs/README.md`, `frontend/src/content/help/categories.json`.
  - Uitzondering: `firmware/platformio.ini` is van track C (alleen `FIRMWARE_VERSION`).
- Elke modelwijziging krijgt een Alembic-migratie; test hem op een testdatabase (zie "Lokaal testen").
- Na schema- of routewijzigingen: types genereren (`npx openapi-typescript http://localhost:<poort>/openapi.json --output src/types/schema.d.ts`).
- Controles: backend `.venv/bin/pytest` en `.venv/bin/ruff check .`; frontend `npm run lint` (draait ook
  `vue-tsc --build`), `npm run build` en `npm run test`. Voeg geen nieuwe meldingen toe.
- **Firmware** volgt de skills `esp32-development` en `device-koppeling`:
  - na elke firmwarewijziging `pio run -e dev`, `pio run -e prod`, `pio run -e ota` en `pio test -e native` (vanuit
    `firmware/`; `pio` staat in `~/.platformio/penv/bin/`);
  - de flash blijft onder 85 % van een app-partitie; na het verbinden blijft minstens 50 KB interne heap vrij;
  - modules blokkeren nooit: `begin()` plus `maintain()` op `millis()`; de kalibratie loopt in stappen, niet in een lus.
- **OTA naar het dev-bord:** agents mogen firmware via `appcreator flash --env ota` naar het dev-bord sturen en daarna
  zelf controleren met `tools/watch_device.py` en `GET /api/v1/devices/<id>` (`firmware`, `online`, `reset_reason`).
  Nooit via USB flashen. De eindtest op het apparaat doet de gebruiker (hardwarestop).
- **Simulator eerst:** elk nieuw commando of topic werkt in `tools/simulate_device.py` voordat het bord het krijgt.
- **Privacy:** de GPS-positie (lat/lon van de communicator) wordt nooit gelogd (ook niet met `LOG_DEBUG`), verstuurd
  of in NVS/flash bewaard. Alleen `target_distance_m` en `target_bearing_deg` gaan naar de backend.
- **Geheimen:** `OTA_PASSWORD` en wifi-gegevens nooit in code, docs of logs.
- **Shell in worktrees:** geen `cd x && y` of `cd x; y`, geen `git -C`, geen heredocs, geen shell-lussen (de hook
  `.claude/hooks/worktree-shell-guard.py` weigert die met uitleg). Eén frontend-testbestand:
  `npm --prefix frontend run test -- <bestand>`. Backend vanuit de root van een worktree:
  `backend/.venv/bin/pytest --rootdir=backend -c backend/pyproject.toml backend/tests`. Nooit twee pytest-runs
  tegelijk op dezelfde testdatabase. Geen pipe (`| tail`) achter een testcommando waarvan de uitkomst telt.
- **Geen zware taken naast elkaar:** e2e niet tegelijk met een commit (de pre-commit-hook draait de hele suite),
  firmware-builds of een andere testrun.
- **Processen:** stop elk proces dat je start (uvicorn, vite, browser, simulator) voordat je rapporteert en drop je
  testdatabase; noem de PID's in je rapport.
- Schrijf tests bij wat je bouwt (skill `test-engineer`); een fase is pas klaar als de controles slagen.
  Frontend-tests: `__tests__/<Naam>.spec.ts` naast het component; backend: `backend/tests/test_<onderwerp>.py`;
  firmware: `firmware/test/test_<lib>/test_main.cpp`.
- Documentatie (skill `documentatie`, "Tijdens een fase"): nieuwe route → `meta.help` en een conceptartikel in
  `frontend/src/content/help/`; nieuwe configuratievariabele → `docs/configuratie.md`; nieuw CLI-commando of
  beheertaak → `docs/beheer.md`. Docs: hooguit 400 woorden, elk doc in de index, `npx prettier --check src/content/help`.
- Na elke fase schrijft de leider "Stand na fase N" in dit document en een faseverslag in deze map.
- **Poorten:** Postgres **5434**, backend **8200**, frontend **5300**; testbackends van agents **8201–8209**
  (track A 8201, B 8202, C 8203); end-to-end **8210/5310**; MQTT **1885**.

### Lokaal testen zonder de database van de gebruiker te raken

1. Testdatabase: `docker exec questgame-postgres createdb -U postgres questgame_<naam>_test`
   (de naam moet "test" bevatten).
2. Testbackend: `DATABASE_URL=postgresql+asyncpg://postgres:postgrespassword@localhost:5434/questgame_<naam>_test .venv/bin/uvicorn app.main:app --port <8201+>`.
3. Ruim daarna op: testbackend stoppen, `docker exec questgame-postgres dropdb -U postgres questgame_<naam>_test`.

### Commando's die de gebruiker typt (hardwarestop)

| Commando | Wat het doet | Let op |
| :--- | :--- | :--- |
| `appcreator flash --env ota` | Firmware via wifi naar het bord | Leest `OTA_PASSWORD` en `OTA_HOST` uit de `.env` in de projectroot (`firmware/scripts/ota_env.py`); macOS vraagt "Lokaal netwerk" voor de terminal |
| `appcreator flash` | Firmware via USB (als OTA niet lukt) | Pauzeert het meelezen van `appcreator dev`; lukt uploaden niet: BOOT ingedrukt houden en op RST drukken |
| `appcreator dev` | Alles starten met gecombineerde logs | De firmwarelogs komen via het topic `log` in de backendlogs |
| `backend/.venv/bin/python tools/watch_device.py …` | Meekijken op MQTT (log, mode, compass, cmd) | Beheercredentials uit `.env`, worden nooit getoond |

## Besluiten (afgestemd met de gebruiker)

- **Naam:** tussensprint `sprint-5b-kompas`, branch `sprint/5b-kompas`; de nummers van sprint 6–8 blijven gelijk.
- **Positie (privacy):** de communicator leest zijn GPS-positie alleen in het geheugen om peiling en afstand naar het
  doel te berekenen. De positie wordt nooit verstuurd, gelogd of bewaard. **Afstand en peiling naar het doel gaan wel
  naar de app** (keuze gebruiker: handig bij het testen, en bewust geaccepteerd dat dat ongeveer verraadt waar het kind
  is). `08-randvoorwaarden-en-scope.md` wordt hierop aangepast (integratie).
- **Wie kiest het doel:** de **open quest** van de speler (`quests.place_id`). Er komt een questtype `go_to_place`
  (`place_id` verplicht, `radius_m` 5–30, standaard 10). Instructie: "Ga naar {plek}. Volg het licht van je
  communicator.", `energy_reward` 10, `source` `test`.
- **Testopdracht:** omdat er nog geen verhaal is, geeft de beheerder een testopdracht op #9:
  `POST /player/test-quest` (plek, straal) en `DELETE /player/test-quest`. Staat er al een quest open (bijv. de
  onboardingquest), dan krijgt die de nieuwe status `cancelled`: er mag maar één quest open staan. Stoppen zet de
  testquest op `cancelled`. "Onboarding opnieuw starten" maakt de onboardingquest weer aan.
- **Kompasstand per apparaat:** `devices.compass_mode` = `off` | `north` | `quest` (standaard `quest`), in te stellen
  op #9 met `PUT /devices/{id}/compass`. `quest` zonder open quest met plek = de kop zoals in sprint 5.
- **Bericht naar het apparaat:** nieuw retained topic `compass` (backend → apparaat, QoS 1), zoals `mode`:
  `{"v":1,"mode":"off"}`, `{"v":1,"mode":"north"}` of
  `{"v":1,"mode":"target","lat_e6":52123456,"lon_e6":5123456,"radius_m":10}`. Coördinaten als gehele getallen in
  micrograden (het contract kent geen float). De backend rekent `quest` om naar `target` of `off`. De firmware bewaart
  het laatste bericht in NVS, zodat de ring buiten zonder wifi blijft werken.
- **Opnieuw publiceren** (`publish_compass(device)`): bij een andere `compass_mode`, een testquest geven of stoppen,
  een verplaatste of verwijderde plek van de open quest, koppelen, ontkoppelen en reset (dan `off`), en na elke
  verbinding van de backend met de broker (zoals `publish_all_modes`). Sprint 6 roept dezelfde functie aan bij het
  afsluiten van een quest.
- **Kalibratie:** commando `calibrate_compass` (`seconds` 10–60, standaard 20): draai rondjes en achtjes; de ring
  toont de voortgang. Daarna gaan de correcties (hard-iron offset per as en soft-iron schaal per as, uit min/max) naar
  NVS. Ack direct (`started`); het resultaat komt als logregel en in het onderdeel `compass` (`detail`
  "gekalibreerd"/"niet gekalibreerd"). Te weinig spreiding (bijv. niet gedraaid) → kalibratie verworpen, oude blijft.
- **Koers:** kantelcorrectie met de versnellingsmeter (LSM6DS3TR-C), daarna +2,5° afwijking (NL, 2026) voor het
  geografische noorden. `heading_deg` wordt die gecorrigeerde koers (beschrijving in het contract bijwerken).
- **Ring:** voorrang tests > `unlinked` > kompas > kop. Noorden ijsblauw, doel goud, binnen de straal groen
  pulserend, zonder fix een zwak rondlopend goud licht. Interpolatie tussen twee leds. De oriëntatie van de ring ten
  opzichte van het kompasbordje komt als constanten in `firmware/src/pins.h` (`RING_LED0_DEG`, `RING_CLOCKWISE`, en zo
  nodig een assenomzetting van het kompas t.o.v. de versnellingsmeter); de waarden worden bij de hardwarestop bepaald.
- **Metingen:** nieuw `target_distance_m` (int, meters) en `target_bearing_deg` (0–360, peiling vanaf de communicator
  naar het doel), alleen in stand `target` met een GPS-fix; in de telemetrie en de live-stream.
- **Firmware:** versie **0.6.0**, eigendom van track C.
- **Wie mag:** alle nieuwe endpoints alleen de beheerder (403 voor de speler).
- **Ring uitlijnen (besloten na fase 3, 2026-11-07):** het kompasbordje zit verticaal in de koker; de led-ring ligt
  haaks op de koker. De naald rekent daarom niet meer met de koers van +x van een plat bordje, maar met het vlak van
  de ring. Uitlijnen via de app (fase 3b) vervangt `RING_LED0_DEG`; `RING_CLOCKWISE` blijft een constante. Geen led
  hoeft op een vaste plek te zitten.

## Fase 1 – Fundament (sequentieel)

**Doel**: het contract, het datamodel, de schema's en stubs vastleggen, zodat de drie tracks dezelfde aannames maken.

- **Contract** (skill `device-koppeling`): in `contract/messages.json` het topic `compass` (backend → apparaat,
  QoS 1, retained) met de drie vormen hierboven en een lijst `compass_modes` (`off`, `north`, `target`); het commando
  `calibrate_compass` (`seconds` int 10–60, standaard 20); de metingen `target_distance_m` en `target_bearing_deg`;
  de nieuwe beschrijving van `heading_deg`. Geen versieverhoging (alles is nieuw en optioneel). Gegenereerde code in
  `backend/app/iot/contract.py` en `firmware/lib/contract/` bijwerken; `backend/tests/test_contract.py` en
  `firmware/test/test_contract/` groen.
- **Broker-rechten** (`backend/app/iot/dynsec.py`): het apparaat mag `devices/<id>/compass` lezen, de backendrol mag
  het publiceren; wordt bij het opstarten bijgewerkt zoals bij `mode`. Test in `test_dynsec_sync.py`.
- **Datamodel:** migratie `0007_compass` met `devices.compass_mode` (string(8), niet leeg, server_default `quest`).
  In `backend/app/models/quest.py`: `QuestStatus.CANCELLED = "cancelled"`, `QuestSource.TEST = "test"` (strings,
  geen DB-wijziging). Migratietest toevoegen aan `test_migrations.py`.
- **Catalogus** (`backend/app/services/quest_catalog.py`): `QuestType.GO_TO_PLACE` met `GoToPlaceParams`
  (`place_id` int verplicht, `radius_m` int 5–30, standaard 10), plus de vaste instructie, beloning en bron hierboven.
- **Schema's** (`backend/app/schemas/device.py`, `backend/app/schemas/player.py`):
  - `CompassMode` (`off`/`north`/`quest`), `CompassUpdate {mode}`;
  - `CompassState {mode, target: CompassTarget | null}` met `CompassTarget {quest_id, place_id, place_name, radius_m}`
    (geen coördinaten nodig in de app); `DeviceRead.compass: CompassState`;
  - `TestQuestCreate {place_id, radius_m = 10}`, `TestQuestRead {id, place_id, place_name, radius_m, instruction}`.
- **Gedeelde bouwer:** `build_compass_state(db, device) -> CompassState` en `resolve_compass_message(db, device)`
  (het bericht voor het topic) in `backend/app/services/compass.py`: in het fundament met de echte opzoeklogica (open
  quest van `device.player_id` met type `go_to_place` en een plek die niet `dismissed` is), want `DeviceRead` en
  track A hebben hem allebei nodig. Eigenaar daarna: track A. `publish_compass` zelf is track A.
- **Endpoint-stubs** (501, met `responses=`):

  | Methode | Pad | Wie mag | Router | Track |
  | :--- | :--- | :--- | :--- | :--- |
  | PUT | `/devices/{device_id}/compass` | beheerder | `devices.py` | A |
  | POST | `/player/test-quest` | beheerder | `player.py` | A |
  | DELETE | `/player/test-quest` | beheerder | `player.py` | A |

  `test_roles.py` uitbreiden met deze drie (speler → 403).
- **Foutcodetabel** (de enige bron, ook voor tests en e2e):

  | Endpoint | Situatie | Code | Wat de gebruiker ziet |
  | :--- | :--- | :--- | :--- |
  | PUT `/devices/{id}/compass` | apparaat bestaat niet | 404 | backend-`detail` |
  | | `mode` niet `off`/`north`/`quest` | 422 | formulierfout (frontend kan dit niet sturen) |
  | | speler-cookie | 403 | — |
  | | gelukt | 200 met `DeviceRead` | — |
  | POST `/player/test-quest` | plek bestaat niet of is `dismissed` | 404 | frontendtekst "Deze plek bestaat niet meer." |
  | | `radius_m` buiten 5–30 | 422 | formulierfout |
  | | geen apparaat gekoppeld aan de speler | 409 | backend-`detail` ("Er is geen communicator gekoppeld.") |
  | | speler-cookie | 403 | — |
  | | gelukt | 201 met `TestQuestRead` | — |
  | DELETE `/player/test-quest` | geen open testquest | 204 (niets te doen) | — |
  | | speler-cookie | 403 | — |
  | | gelukt | 204 | — |

  Controleer per rij tegen `useApiError`/`useFormFeedback` of de backend-`detail` of een tekst via `messages` getoond
  wordt, en zet dat in "Stand na fase 1".
- **Contracttests (stubs):** `backend/tests/test_contract_compass.py` (verwacht 501 van de drie stubs), eigendom van
  track A.
- **Testhulpen:** in `backend/tests/factories.py` een scenario "gekoppelde speler met een plek" (apparaat, speler,
  speelveld met één plek); in `frontend/src/test/fixtures/` fixtures voor `DeviceRead.compass` in drie toestanden
  (`off`, `north`, `quest` met doel) en een `TestQuestRead`, plus telemetrie met `heading_deg`/`target_distance_m`.
- **Frontend:** `npx shadcn-vue@latest add select` (kaart van track B), types genereren.
- **Documentatie-index:** stub `docs/onderdelen/kompas.md` met regel in `docs/README.md`; categorie `apparaten`
  bestaat al voor het hulpartikel.
- **Navigatie:** geen nieuw scherm; de kaart komt op #9, tab Overzicht (track B plaatst hem).

## Stand na fase 1 (Fundament) – klaar

### Besluiten

- **Foutcodetabel (herzien in fase 1):** `useApiError` toont de backend-`detail` nooit. Wat de gebruiker ziet:
  - PUT `/devices/{id}/compass` 404 → frontendtekst via `messages` ("Dit apparaat bestaat niet meer.").
  - POST `/player/test-quest` 404 → `messages {404: 'Deze plek bestaat niet meer.'}`; 409 → `messages {409: 'Er is
    geen communicator gekoppeld.'}`; 422 `radius_m` → veldfout via `useFormFeedback` (veld heet `radius_m`, anders
    `fieldMap`).
  - 403 overal → de generieke tekst.
- **Resolutie** (`services/compass.py`): `north` blijft `north`, ook ontkoppeld (op de ring wint `unlinked`); `quest`
  zonder speler, zonder open `go_to_place`, of met een `dismissed` plek → `off`. `enabled=false` telt niet mee.
- **Contract:** extra `compass_radius_m {min:5,max:30}`. Er is geen generator: `contract.py` en `firmware/lib/contract/`
  worden met de hand bijgewerkt (skill `device-koppeling`).

### Datamodel

- Migratie `0007_compass`: `devices.compass_mode` String(8), not null, server_default `quest`. Enum `CompassMode` in
  `backend/app/models/device.py`. `QuestStatus.CANCELLED`, `QuestSource.TEST` in `models/quest.py`.

### Backend

- `backend/app/iot/contract.py`: `KIND_COMPASS`, `COMPASS_QOS`/`COMPASS_RETAIN`, `COMPASS_*`, model `Compass`,
  `CalibrateCompassArgs`. `dynsec.py`: apparaat leest `devices/<id>/compass`, backend publiceert `devices/+/compass`.
- `quest_catalog.py`: `QuestType.GO_TO_PLACE`, `GoToPlaceParams`, `GO_TO_PLACE_REWARD`, `GO_TO_PLACE_INSTRUCTION`,
  `go_to_place_instruction(name)`.
- `backend/app/services/compass.py`: `build_compass_state(db, device)`, `resolve_compass_message(db, device) -> dict`
  (gecontroleerd tegen `contract.Compass`), `device_read(db, device) -> DeviceRead`. **Gebruik altijd `device_read`**:
  `DeviceRead.model_validate(device)` werkt niet meer (`compass` is geen kolom). De WebSocket stuurt geen `DeviceRead`.
- `player.py`: constanten `PLACE_GONE` en `NO_DEVICE` klaar voor track A.
- `backend/tests/factories.py`: `make_linked_player_with_place(db) -> (player, device, place)` (plek "Schuur",
  `SHED_LAT_E6`/`SHED_LON_E6`), `make_go_to_place_quest(db, player, place, radius_m=10, source=TEST)`.
- Tests: `test_compass.py` (9), `test_contract_compass.py` (stubs → 501), `test_roles.py`, `test_contract.py`,
  `test_dynsec_sync.py`, `test_migrations.py`, `test_player_setup.py`, `test_device_schemas.py`.

### API

- Stubs (501, alleen beheerder): `PUT /devices/{device_id}/compass`, `POST /player/test-quest` (201),
  `DELETE /player/test-quest` (204). `DeviceRead.compass: CompassState` op alle device-routes.

### Firmware

- `firmware/lib/contract/`: `KIND_COMPASS`, `COMPASS_MODE_*`, `COMPASS_RADIUS_M_MIN/MAX`, `MEASURE_TARGET_*`,
  `CMD_CALIBRATE_COMPASS`; `CompassMessage`, `isCompassMode`, `parseCompass`, `buildCompass` (voor NVS),
  `Command.calibrateSeconds`. **Let op track C:** `commands.cpp` heeft nog geen tak voor `calibrate_compass` en ackt nu
  `ok=true` zonder iets te doen.

### Frontend

- `components/ui/select/` (via `frontend/scripts/shadcn-add.sh select`). `schema.d.ts` gegenereerd.
- `src/types/device.ts`: `Device.compass` (verplicht), `CompassMode`, `CompassTarget`, `CompassState`,
  `CompassUpdate`; `src/types/player.ts`: `TestQuestCreate`, `TestQuestRead`.
- `src/test/fixtures/compass.ts`: `compassOff`, `compassNorth`, `compassQuestNoTarget`, `compassQuestTarget`;
  `deviceCompassOff/North/Quest/Unlinked`; `testQuestCreate`, `testQuestRead` (plek 4 "de grote eik" uit `places`);
  `testQuestPlaceGone` (404), `testQuestNoDevice` (409); `telemetryWithTarget`, `telemetryHeadingOnly`,
  `makeTargetTelemetryEvent(distance)`. `makeDevice` geeft standaard `compass: {mode:'quest', target:null}`.

### Docs

- Stub `docs/onderdelen/kompas.md`, regel in `docs/README.md`.

### Nog open

- Geen. Controles groen op `4bb438b`: pytest 817, ruff, lint, build, vitest 558, `pio run -e dev`, native 48/48.

## Fase 2 – Kompas bouwen (parallel)

**Doel**: backend, frontend en firmware bouwen tegelijk tegen het contract en de stubs uit fase 1.

<!-- Eigendom is machineleesbaar voor `.claude/skills/sprint-plan/check_ownership.py`. -->

### Track A – Backend en simulator

- Eigendom: `backend/app/services/compass.py`, `backend/app/api/v1/endpoints/devices.py`,
  `backend/app/api/v1/endpoints/player.py`, `backend/app/api/v1/endpoints/play_area.py`,
  `backend/app/services/onboarding.py`, `backend/app/services/player.py`, `backend/app/iot/service.py`,
  `backend/app/main.py`, `backend/tests/test_compass.py`, `backend/tests/test_contract_compass.py`,
  `backend/tests/test_test_quest.py`, `backend/tests/test_device_mode.py`, `backend/tests/test_onboarding.py`,
  `tools/simulate_device.py`, `tools/watch_device.py`, `backend/tests/test_simulator.py`,
  `backend/tests/test_watch_device.py`, `docs/beheer.md`
- `publish_compass(broker, db, device)` en `publish_all_compass(...)` in `backend/app/iot/service.py` (of
  `services/compass.py`), aangeroepen na elke verbinding naast `publish_all_modes`.
- `PUT /devices/{id}/compass`: veld bijwerken, publiceren, `DeviceRead` terug.
- `POST`/`DELETE /player/test-quest`: open quest op `cancelled`, testquest aanmaken, publiceren naar het gekoppelde
  apparaat; bij `DELETE` alleen een open quest met `source` `test`.
- Opnieuw publiceren bij PATCH/DELETE van de plek van de open quest (`play_area.py`) en bij koppelen, ontkoppelen en
  reset (`onboarding.py`).
- WebSocket: `DeviceRead` met de nieuwe `compass` gaat al mee waar `device` wordt uitgezonden; controleer dat.
- Simulator: abonneert op `compass`, logt de stand ("kompas: doel 10 m straal"), antwoordt op `calibrate_compass`
  (ack `started`, na `seconds` een logregel "kalibratie klaar"), en stuurt in stand `target` een nep-
  `target_distance_m` die per telemetriebericht 5 m kleiner wordt tot 0, plus een `target_bearing_deg`.
  `watch_device.py` toont ook het topic `compass`.
- Tests: resolutie per stand (geen quest, quest zonder plek, `go_to_place`, `dismissed` plek), publicatiemomenten
  (met een nep-broker), rechten, simulator.

### Track B – Frontend

- Eigendom: `frontend/src/components/devices/DeviceCompassCard.vue` (+ spec),
  `frontend/src/views/devices/DeviceDetailView.vue` (+ spec), `frontend/src/content/help/apparaten/kompas.md`
- Kaart "Kompas" op #9, tab Overzicht, onder "Koppeling":
  - Stand (select): "Uit", "Noorden", "Doel van de opdracht" → `PUT /devices/{id}/compass`.
  - Huidig doel uit `device.compass.target` ("Wijst naar: Schuur (straal 10 m)"), of "Geen opdracht met een doel".
  - Testopdracht: keuzelijst van de plekken (uit `GET /play-area`, zonder `dismissed`), straal (5–30 m), knoppen
    "Testopdracht geven" en "Testopdracht stoppen"; uitgeschakeld met uitleg als er geen speler gekoppeld is.
  - "Kompas kalibreren" stuurt `calibrate_compass` met 20 s, met de uitleg "Draai de communicator 20 tellen in rondjes
    en achtjes."
  - Laatste koers (`heading_deg`) en afstand (`target_distance_m`) uit de telemetrie, met tijdstip.
- Werkt tegen de fixtures uit het fundament; foutmeldingen volgens de foutcodetabel.
- Conceptartikel "Kompas" in de helpcategorie `apparaten`, en `meta.help` niet nodig (geen nieuwe route).

### Track C – Firmware

- Eigendom: `firmware/lib/compass/**`, `firmware/test/test_compass/**`, `firmware/src/compass.cpp`,
  `firmware/src/compass.h`, `firmware/src/led_ring.cpp`, `firmware/src/led_ring.h`, `firmware/src/head.cpp`,
  `firmware/src/head.h`, `firmware/test/test_head/**`, `firmware/src/sensors.cpp`, `firmware/src/sensors.h`,
  `firmware/src/main.cpp`, `firmware/src/mqtt_link.cpp`, `firmware/src/mqtt_link.h`, `firmware/src/commands.cpp`,
  `firmware/src/config_store.cpp`, `firmware/src/config_store.h`, `firmware/src/components.cpp`,
  `firmware/src/pins.h`, `firmware/platformio.ini`
- `lib/compass` (zonder Arduino-code, native getest):
  - kalibratie uit min/max per as (offset en schaal), verwerpen bij te weinig spreiding;
  - koers met kantelcorrectie (versnelling + magneetveld) en afwijking +2,5°;
  - peiling en afstand tussen twee punten in micrograden (haversine/equirectangular is genoeg binnen een speelveld);
  - ringpatroon: richting relatief aan de koers → 8 kleuren met interpolatie, plus de standen geen fix, aangekomen,
    noorden; met `RING_LED0_DEG` en `RING_CLOCKWISE` als parameters.
  - Testgevallen o.a.: noorden bij koers 0/90/180/270, interpolatie bij 22,5°, kantelen 20° verandert de koers < 3°,
    afstand en peiling tussen twee bekende punten (controleer met een Python-berekening), wrap-around 359°→1°.
- `src/compass.{h,cpp}`: retained topic `compass` lezen (via `mqtt_link`), het bericht in NVS bewaren
  (`config_store`), GPS-positie lezen (`getLat`/`getLon`, alleen bij een fix, alleen in het geheugen), de
  kalibratieroutine in stappen, de ring tekenen via `led_ring` (nieuwe `paintCompass`, voorrang zoals in de
  besluiten), en `target_distance_m`/`target_bearing_deg` als metingen.
- `sensors.cpp`: de gecorrigeerde `heading_deg`; de GPS-positie alleen doorgeven aan `compass`, nergens loggen.
- Onderdeel `compass`: `detail` "gekalibreerd"/"niet gekalibreerd".
- Assen: controleer in de datasheet/schema van de ADA-5543 of de assen van LIS3MDL en LSM6DS3TR-C gelijk liggen;
  zo niet, leg de omzetting vast in `pins.h` met bron.
- `FIRMWARE_VERSION` naar 0.6.0. Na groene builds en native tests: OTA naar het dev-bord, controleren dat 0.6.0
  draait en verbonden is, en met `tools/watch_device.py` dat een gepubliceerd `compass`-bericht wordt gelezen.

## Stand na fase 2 (Kompas bouwen) – klaar

### Besluiten

- **Ring-voorrang (herzien in fase 2):** tests > kalibratie > `unlinked` > kompas > kop. Een kalibratie wint van
  `unlinked`, zodat de beheerder de voortgang ziet.
- `calibrate_compass` ackt `ok` (= gestart) of `ok=false` met `sensor_unavailable`; er is geen ack-waarde "started".
- GPS-fix telt vanaf 4 gebruikte satellieten; de positie verloopt na 15 s; in stand `target` wordt hij elke 1 s gelezen.
- Kalibratie verworpen bij < 10 metingen, spreiding < 30 µT op een as, of verhouding tussen assen > 2,5.
- Stand `north` zonder koers: zwak rondlopend ijsblauw.
- PATCH van een plek publiceert alleen bij gewijzigde `lat`/`lon`.

### Backend

- `backend/app/iot/service.py`: `publish_compass(broker, session, device)`, `publish_compasses(...)`,
  `publish_all_compass(session, broker)` (in `_on_connected` na `publish_all_modes`).
- `backend/app/services/compass.py`: `devices_of_player`, `devices_pointing_to_place`, `give_test_quest` (fouten
  `PlaceGone`, `NoLinkedDevice`), `stop_test_quest`.
- Publicatiemomenten: PUT compass, POST/DELETE test-quest, POST `/devices`, ontkoppelen, reset, PATCH/DELETE/dismiss
  van een plek. **Ontbreekt:** koppelen bij de eerste player-login in `backend/app/api/v1/endpoints/auth.py` (niet in
  een eigendomslijst) → integratie.
- Simulator: abonneert op `compass`, logt de stand, `calibrate_compass` (ack, na `seconds` "kalibratie klaar"),
  `target_distance_m` 60 → 0 in stappen van 5, `target_bearing_deg` 135. `watch_device.py` toont `compass`.
- Tests: `test_contract_compass.py` (foutcodetabel), `test_test_quest.py`, `test_compass.py`, simulator, watch_device.

### API

- `PUT /devices/{id}/compass`, `POST /player/test-quest` (201), `DELETE /player/test-quest` (204) gebouwd.

### Frontend

- `frontend/src/components/devices/DeviceCompassCard.vue` (props `device`, `reading`, `busy`; events `updated`,
  `command`), geplaatst in `DeviceDetailView.vue` (houdt `compassReading` bij uit telemetrie en live-events).
- testids: `compass-distance`, `compass-heading`, `compass-target`, `compass-no-target`, `compass-mode`,
  `compass-calibrate`, `test-quest-give`, `test-quest-stop`, `test-quest-place`, `test-quest-radius`,
  `test-quest-error`.
- De kaart roept `api.put/post/delete` direct aan → in de integratie naar `services/devices.ts`/`services/player.ts`.
- Conceptartikel `frontend/src/content/help/apparaten/kompas.md`.

### Firmware (0.6.0)

- `firmware/lib/compass/`: `compass_math.*` (kalibratie, koers met kantelcorrectie +2,5°, geo, GPS-registers),
  `compass_ring.*` (patronen, `Layout{led0Deg, clockwise}`, `choose()` voor de voorrang). Native: `test_compass` (21).
- `firmware/src/compass.{h,cpp}`: retained `compass` via `mqtt_link::onCompass`, NVS-sleutels `compass` en
  `compass_cal`, `led_ring::paintCompass`, `compass::ownsRing()`.
- `pins.h`: `RING_LED0_DEG = 0`, `RING_CLOCKWISE = true`, `MAG_SIGN_X/Y/Z = 1` (assen gelijk aangenomen; bron
  Adafruit-bordbestand en Adafruit_AHRS) → bepalen bij de hardwarestop.
- Flash 18,0 %, RAM 18,9 %, heap na verbinden ~228 KB. OTA: 0.6.0 draait op firebeetle, `compass` "niet
  gekalibreerd". Het lezen van een retained `compass`-bericht is nog niet op het bord gecontroleerd → integratie.

### Nog open (integratie)

- `auth.py`: `publish_compass` na `publish_mode` bij koppelen, met test.
- Servicefuncties voor de kaart.
- De live-stream-array in `firmware/src/live_stream.cpp` (10 items) is nu precies vol; met `KEYPAD_ENABLED=1` valt
  `button_pressed` weg → todo.
- Retained `compass` lezen op het bord controleren met de backend van de sprintbranch.

## Fase 3 – Integratie (sequentieel)

**Doel**: tracks samenvoegen, types genereren, fixtures tegen de echte backend controleren en de stromen end-to-end
testen.

- Mergen in stappen (A → pytest/ruff; B → lint/build/test; C → pio-builds, native tests en `test_contract.py`).
- Types opnieuw genereren; de fixtures van track B vergelijken met echte antwoorden van `GET /devices/{id}`,
  `POST /player/test-quest`.
- E2E (`frontend/e2e/compass.spec.ts`, met simulator en broker): beheerder kiest "Doel van de opdracht", geeft een
  testopdracht naar een plek, de simulator logt het doel, de kaart toont de afstand die kleiner wordt; testopdracht
  stoppen → de simulator krijgt `off`. Fouten "volgens de foutcodetabel" in fase 1. Let op de gedeelde staat van de
  bestaande specs (onboarding-spec; todo `specs-onafhankelijk-maken.md`).
- Ontwerp bijwerken: `03-hardware-en-koppeling.md` (topic, commando, metingen), `04-datamodel.md`
  (`compass_mode`, `cancelled`, `test`, `go_to_place`), `05-api-en-toegang.md` (drie endpoints),
  `06-schermen.md` (#9 kaart Kompas), `08-randvoorwaarden-en-scope.md` (privacyregel GPS: positie alleen op het
  apparaat, afstand/peiling naar het doel wel naar de app).
- De open vraag `kompas-op-communicator.md` bijwerken met wat er nu gebouwd is (het besluit over het spelgebruik
  blijft bij de game-designer).
- Hardware-checklist voor de gebruiker opstellen (hieronder) en de sprint pas afsluiten na zijn bevestiging.

### Hardwarestop (gebruiker) (herzien in fase 3)

1. Firmware 0.6.0 staat erop (al via OTA); #9 toont 0.6.0 en online.
2. #9, kaart **Kompas**: stand **"Noorden"**. Druk op **"Kompas kalibreren"** en draai de communicator 20 tellen in
   rondjes en achtjes; de ring vult zich. Daarna onder Onderdelen bij Kompas "gekalibreerd". Staat er "Kalibratie
   verworpen", probeer het opnieuw, verder van metaal.
3. **Ring uitlijnen** (herzien na fase 3b): druk op "Ring uitlijnen", houd de communicator rechtop en draai tot de
   brandende led naar het noorden wijst (kompas van de telefoon), druk op "Vastleggen". Daarna in stand "Noorden":
   draai de communicator; het ijsblauwe licht moet op het noorden blijven. Draait het de verkeerde kant op, dan zet de
   leider `RING_CLOCKWISE` om en de firmware via OTA opnieuw op het bord.
4. Schuin houden (± 20°): het licht blijft ongeveer op het noorden.
5. Buiten (communicator gekoppeld aan de speler): stand **"Doel van de opdracht"**, testopdracht naar een plek ≥ 30 m
   verderop (een open opdracht zoals de onboarding wordt afgebroken; "Onboarding opnieuw starten" maakt hem weer aan).
   De kaart toont "Wijst naar: <plek>". Zonder fix (< 4 satellieten) loopt een zwak goud licht rond, met fix wijst
   goud naar de plek; de afstand komt elke 10 s (sneller in de tab Live); binnen de straal pulseert de ring groen.
   Wifi uit/buiten bereik: de ring blijft wijzen.
6. **"Testopdracht stoppen"** → de ring toont weer de kop; de kaart toont "Geen opdracht met een doel".

## Stand na fase 3 (Integratie) – klaar (wacht op de hardwarestop)

### Backend

- `auth.py`: `publish_compass` na `publish_mode` bij koppelen; test
  `test_linking_again_points_the_compass_at_the_open_test_quest` in `test_test_quest.py`.
- `tools/watch_device.py compass <id> off|north` en `compass <id> target --lat --lon --radius` (retained, QoS 1,
  gecontroleerd tegen `contract.Compass`); gedocumenteerd in `docs/beheer.md` en `tools/README.md`.

### Frontend

- `setCompass` in `frontend/src/services/devices.ts`; `giveTestQuest`/`stopTestQuest` in het nieuwe
  `frontend/src/services/player.ts`; spec `frontend/src/services/__tests__/compass.spec.ts`.
- Types opnieuw gegenereerd; fixtures kloppen met de echte antwoorden.
- E2E `frontend/e2e/compass.spec.ts` (6 tests, project `flows`), hele suite 25/25, twee keer groen.

### Ontwerp

- Bijgewerkt: `03`, `04`, `05`, `06`, `08` in `.docs/ontwerp/`. Open vraag `kompas-op-communicator.md` aangevuld (blijft
  open voor de game-designer).

### Todo's

- Nieuw: `.todos/firmware/src/live-stream-array-vergroten.md`. Bijgewerkt: `.todos/frontend/e2e/specs-onafhankelijk-maken.md`.

### Dev-bord

- firebeetle 0.6.0 leest retained `compass` (north, target, off gelogd); staat weer op `off`.

### Nog open

- Hardwarestop door de gebruiker; daarna oriëntatieconstanten in `pins.h` en OTA.
- Kleine ongelijkheid: de firmware logt `Kompas: north`/`off`, de simulator `kompas: noorden`/`uit`.
- Controles groen op `5fb367e`: pytest 883, ruff, lint, `vue-tsc --build --force`, build, vitest 591, e2e 25/25.

## Fase 3b – Ring uitlijnen (sequentieel, toegevoegd na fase 3)

**Doel**: de naald werkt bij elke montage van het kompasbordje: de beheerder lijnt de ring één keer uit via #9, de
firmware rekent het noorden om naar het vlak van de ring.

- **Contract** (skill `device-koppeling`): commando `align_ring` met `step` (string: `start`, `confirm`, `cancel`).
  - `start`: de ring laat led 0 branden (uitlijnmarkering) tot `confirm`/`cancel` of 120 s (dan vanzelf `cancel`).
  - `confirm`: gemiddelde van versnelling en (gekalibreerd) magneetveld over ~1 s; "omhoog" (de as van de koker) =
    richting van de zwaartekracht tegengesteld; referentie led 0 = het noorden geprojecteerd op het vlak loodrecht op die
    as. Bewaard in NVS (sleutel `ring_align`). Logregel "Ring uitgelijnd".
  - Fouten met bestaande codes: `confirm`/`cancel` zonder `start` → `invalid_args`; kompas weg → `sensor_unavailable`.
  - Onderdeel `compass`, `detail`: "niet gekalibreerd" / "gekalibreerd, niet uitgelijnd" / "gekalibreerd en
    uitgelijnd" (of "uitgelijnd, niet gekalibreerd").
- **Firmware** (versie **0.6.1**): `lib/compass` rekent de naald als hoek rond de opgeslagen as, van led 0 naar het
  geprojecteerde noorden, met `RING_CLOCKWISE`. Zonder uitlijning: het oude gedrag (bordje plat, z omhoog,
  `RING_LED0_DEG`). Staat de koker meer dan ~50° uit de opgeslagen "omhoog", dan het zwakke rondlopende licht (geen
  betrouwbare richting). `heading_deg` = de richting waar led 0 naar wijst. Peiling naar het doel gaat via dezelfde
  hoek. Uitlijnen staat op de ring gelijk met kalibreren (tests > kalibreren/uitlijnen > `unlinked` > kompas > kop).
  Native tests: verticaal gemonteerd bordje (as langs +x, +y en −z), kantelen 20° rond de as verandert de naald < 3°,
  uitlijnen en daarna 90° draaien → naald 2 leds verder, de richting van draaien klopt met `RING_CLOCKWISE`.
- **Backend:** `CalibrateCompassArgs`-achtig model voor `align_ring` in `backend/app/iot/contract.py`; commando via de
  bestaande commandoroute.
- **Simulator:** antwoordt op `align_ring` (ack, logregels "Uitlijnen gestart"/"Ring uitgelijnd"/"Uitlijnen
  geannuleerd").
- **Frontend:** kaart Kompas, knop "Ring uitlijnen" → `start`; daarna de uitleg "Houd de communicator rechtop en draai
  tot de brandende led naar het noorden wijst (kompas van je telefoon). Druk dan op Vastleggen." met "Vastleggen"
  (`confirm`) en "Annuleren" (`cancel`). Hint: eerst kalibreren. Hulpartikel `apparaten/kompas.md` bijwerken.
- **Tests:** contract (backend + firmware), simulator, kaartspec, en een e2e-stap in `compass.spec.ts` (uitlijnen →
  simulator logt).
- **OTA** naar het dev-bord met 0.6.1 en controleren met `watch_device.py` (align_ring start/confirm/cancel).
- Ontwerp `03-hardware-en-koppeling.md` (commando, ring-voorrang) bijwerken.

## Stand na fase 3b (Ring uitlijnen) – klaar (wacht op de hardwarestop)

### Besluiten

- `confirm` gebruikt de laatste ~1 s metingen die al bijgehouden worden (geen wachttijd na `confirm`); mislukt hij,
  dan blijft het uitlijnen aan. `start` tijdens een kalibratie mag (de ring toont eerst de kalibratie).
- Voorrang op de ring: tests > kalibratie > uitlijnen > `unlinked` > kompas > kop.

### Contract

- Commando `align_ring` (`step`: `start`/`confirm`/`cancel`), foutcodes `invalid_args`, `sensor_unavailable`.
  Backend `CMD_ALIGN_RING`, `ALIGN_RING_STEP_*`, `AlignRingArgs`; firmware `CMD_ALIGN_RING`, `Command.alignStep`.

### Firmware (0.6.1)

- `lib/compass`: `Alignment {up, led0}`, `align()`, `tiltDeg()`, `MAX_RING_TILT_DEG = 50`, overloads van
  `magneticHeading`/`trueHeading` met `Alignment`; `compass_ring`: `View::Aligning`. Native 79/79 (`test_compass` 30).
- `src/compass`: `startAlignment`, `confirmAlignment`, `cancelAlignment`, `aligned`, `detail()` (vier teksten);
  NVS-sleutel `ring_align`; time-out 120 s. `heading_deg` = richting van led 0 na uitlijnen.
- Dev-bord: 0.6.1 online; gemeten as = +x van het bordje (verticaal, +x langs de koker). Er staat een
  testuitlijning op; de gebruiker lijnt opnieuw uit. `devices.compass_mode` van firebeetle is `north` in de database;
  retained staat `off`.

### Frontend

- Kaart Kompas: "Ring uitlijnen" (`compass-align-start`), uitleg (`compass-align-instruction`), "Vastleggen"
  (`compass-align-confirm`), "Annuleren" (`compass-align-cancel`). Hulpartikel: sectie "Kalibreren en uitlijnen".
- E2E: uitlijnstap in `compass.spec.ts`; suite 26/26.

### Docs

- `03-hardware-en-koppeling.md` (commando, voorrang, rekenwijze), `docs/beheer.md` (beheertaak "Ring uitlijnen").

### Nog open

- Hardwarestop (stappen hieronder in het verslag van fase 3b); `RING_CLOCKWISE` alleen omzetten als het licht verkeerd
  meedraait.
- Controles groen op `f055eae`: pytest 893, ruff, lint, `vue-tsc --build --force`, build, vitest 594, e2e 26/26,
  pio dev/prod/ota (flash 18,0 %), native 79/79.

## Fase 3c – Assen en stabiliteit (sequentieel, toegevoegd tijdens de hardwarestop)

**Aanleiding (hardwarestop, 2026-11-07):** stilstaand rechtop is de koers stabiel (± 1°, 70 s live, 5 Hz). Bij 20°
kantelen in de hand springt hij 30–80° en valt hij vaak weg (NaN). Vermoeden: de assen van de LIS3MDL en de
LSM6DS3TR-C liggen niet gelijk (aangenomen in fase 2), waardoor de kantelcorrectie faalt. Daarnaast: 5 Hz met zwakke
afvlakking, en de kaart toont niet of kalibreren/uitlijnen gelukt is.

- **Diagnose:** de live-stream krijgt ruwe metingen (gekalibreerd magneetveld in de eigen assen van de LIS3MDL, en de
  versnelling) plus `tilt_deg`; de live-array wordt groter (lost todo `live-stream-array-vergroten.md` op). Nieuw
  `tools/compass_axes.py`: neemt de live-stream op terwijl de gebruiker draait en kantelt, en zoekt de assenomzetting
  (24 draaiingen) waarbij de hoek tussen veld en zwaartekracht het constantst is (NL: inclinatie ~67°).
- **Assen instelbaar:** `MAG_SIGN_X/Y/Z` in `pins.h` wordt een volledige omzetting (permutatie + teken).
- **Gyroscoop:** complementair filter (gyro voor de korte termijn, kompas voor de lange), meten op ~25–50 Hz;
  zwaartekracht afgevlakt; korte uitval (NaN) houdt de laatste koers ~1 s vast.
- **Kaart Kompas:** toont live de `detail` van het onderdeel Kompas en de uitkomst van kalibreren/uitlijnen.
- Firmware **0.6.2**, OTA, daarna meet de gebruiker met `compass_axes.py` en zet de leider de omzetting.

## Stand na fase 3c (Assen en stabiliteit) – klaar

### Firmware (0.6.2)

- `lib/compass/src/compass_filter.{h,cpp}` (`Estimator`): zwaartekracht tau 0,3 s met gyro, complementair koersfilter
  (tau 1 s, max 45°/s correctie), gyro-nulpunt leren, 1 s vasthouden. `compass_math`: `AxisMap`, `remap`, `wrap180`.
- `sensors.cpp`: eigen stap van 25 ms (IMU 104 Hz, gyro ±500 °/s, LIS3MDL 80 Hz). `pins.h`: `MAG_AXES[3] = {1, 2, 3}`
  (na een wijziging de ring opnieuw uitlijnen).
- Live-stream: `mag_x/y/z_ut`, `acc_x/y/z`, `tilt_deg`; `LIVE_MAX_ITEMS=20`, `LIVE_PAYLOAD_SIZE=768`.
- `components::republish()` na kalibreren (gelukt/verworpen) en uitlijnen.

### Tools en frontend

- `tools/compass_axes.py` (`--seconds`, `--save`, `--input`); tests `backend/tests/test_compass_axes.py`.
- Kaart Kompas: `compass-status` (detail van het onderdeel), `compass-outcome` (uitkomst kalibreren/uitlijnen), prop
  `compassLog`.

### Hardwarestop

- Gebruiker: de ring wijst het noorden netjes aan (0.6.2). Niet gedaan: assenmeting, kantelen, buiten met een doel →
  todo `.todos/firmware/src/kompas-hardwaretest-afronden.md`.
