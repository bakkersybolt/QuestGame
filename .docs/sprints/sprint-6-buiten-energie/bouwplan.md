# Sprint 6 – Buiten en energie: bouwplan

Overdrachtsdocument voor de fases van sprint 6. De sprint wordt uitgevoerd door een leider-agent die de fases aan
subagents geeft (skill `sprint-plan`, mode 4). Start met: *"/sprint-plan uitvoeren sprint 6"*.

Plakken uit [`overzicht.md`](../overzicht.md): 27 (continu log synchroniseren), 28 (buiten-periodes), 29 (energie en
eerste contact). Verslagen per fase en van de sprint staan in deze map (`verslag-fase-<n>-<titel>.md`,
`verslag-sprint.md`).

## Doel van de sprint

De communicator logt zolang hij aanstaat en stuurt zijn log in stukken naar de backend zodra hij wifi heeft. De
backend knipt daar de buiten-periodes (rondjes) uit, telt de renstukken en stappen, beoordeelt de open opdracht en
verhoogt de communicatie-energie. Bij 35% meldt Wian zich (eerste contact), daarna volgt een vaste reeks opdrachten
tot 100%. Na deze sprint is de onboarding (stroom D en C) van begin tot eind te spelen, met de simulator én met het
echte apparaat (met een voorlopige herkenning van rennen).

**Klaar als**:

1. Met de simulator (`--scenario`): koppelen → eerste opdracht → een rondje met 2 van de 3 renstukken → #2 toont
   "deels gehaald" met de vervolgopdracht "Nog 1 keer rennen" en de energie op 25% → een rondje met 1 renstuk →
   energie 35%, Wian flitst online, het halve bericht, de communicator krijgt `signal` `contact` → "Verder opladen"
   toont de volgende opdracht uit de reeks → na de reeks 100% en het heldere bericht van Wian (stroom C, D).
2. #6 Rondjes en #7 Rondje tonen elk rondje met tijd buiten, renstukken, tijdlijn en het resultaat per eis;
   "Opnieuw berekenen" werkt; tijdens het binnenkomen toont #7 "Stukken komen binnen (N ontvangen)".
3. Een stuk dat dubbel binnenkomt wordt één keer opgeslagen; valt de verbinding halverwege weg, dan gaat de
   communicator (en de simulator) de volgende keer verder zonder verlies.
4. Op het echte apparaat (hardwarestop): een rondje buiten met de communicator verschijnt na thuiskomst in #6/#7 en
   de energie stijgt.

## Huidige situatie

Gecontroleerd op `main` (`95da96a`, na de merge van sprint 5b).

- **Backend**
  - Modellen: `Quest` (`backend/app/models/quest.py`) heeft al `parent_quest_id`, `QuestSource.FOLLOW_UP` en de
    statussen `partial`/`cancelled`. `Guardian.revealed_at` en `Message.template_key` bestaan
    (`uq_messages_player_template`). Laatste migratie: `0007_compass`.
  - Questcatalogus: `backend/app/services/quest_catalog.py`: `run_intervals`, `stand_still`, `be_outside`,
    `go_to_place`, en de onboardingconstanten `ONBOARDING_QUEST_*` (beloning 30).
  - Koppelen en reset: `backend/app/services/onboarding.py` (`link_device`, `reset_onboarding`, `mode_for_energy`:
    onder 50 `low_energy`, anders `connected`).
  - Controlescherm: `build_console_read` in `backend/app/services/console.py`. `notify_console(player_id)` in
    `backend/app/services/console_events.py` stuurt een seintje over `/console/stream`.
  - MQTT: `handle_device_message` in `backend/app/iot/handlers.py` (telemetry, status, info, components, log, ack;
    live/diag zonder database) en `IotService` in `backend/app/iot/service.py` (`publish_mode`, `publish_compass`,
    `_prune_loop` met `TELEMETRY_KEEP_DAYS`). `Broker.send_command` staat in `backend/app/iot/broker.py`. Een
    commando opslaan en versturen gebeurt nu alleen in het endpoint `send_command` in
    `backend/app/api/v1/endpoints/devices.py` (~r. 287).
  - Rechten: `backend/tests/test_roles.py` (`ADMIN_CALLS`, `PLAYER_CALLS`). Testhulpen: `backend/tests/factories.py`
    (`make_linked_player`, `make_go_to_place_quest`, …).
- **Contract** (`contract/messages.json`, met de hand gespiegeld in `backend/app/iot/contract.py` en
  `firmware/lib/contract/`)
  - Topics: `telemetry`, `status`, `info`, `log`, `ack`, `cmd`, `live`, `components`, `diag`, `mode`, `compass`.
  - Niets bestaat nog voor logstukken, de bevestiging, `signal`, `storage_full` of `activity`. `lux` en `uv_index`
    staan nog in het ontwerp (`03`).
- **Firmware** (0.6.2)
  - Sensoren worden gelezen in `firmware/src/sensors.cpp`: stappen (cumulatieve teller), temperatuur/vocht,
    batterij (elke 2 s), satellieten (5 s, 1 s in kompasstand `target`). `wifi_link::rssi()` staat er ook.
  - Er is nog geen indeling in stil, lopen en rennen.
  - Telemetrie gaat alleen over MQTT als er verbinding is (`sendTelemetry` in `firmware/src/main.cpp`, elke 10 s).
  - LittleFS (~3,9 MB, partitie `spiffs` in `firmware/partitions_16MB.csv`) wordt alleen-lezen gemount door
    `voice::begin()` (`firmware/src/voice.cpp`) en bevat ~96 KB stem. Er bestaat nog geen code die naar flash
    schrijft. **`pio run -t uploadfs` wist de hele partitie.**
  - Tijd: `firmware/src/time_sync.cpp` (NTP). Zonder wifi is er geen kloktijd (1970) en is er geen RTC; berichten
    dragen alleen `uptime_ms`.
  - MQTT: esp-mqtt in `firmware/src/mqtt_link.cpp`, uitgaande buffer 2048 B, binnenkomend hooguit 512 B.
  - Commando's: `commands::handle()` in `firmware/src/commands.cpp`. Alleen `play_phrase` herkent een dubbel
    commando-id.
  - Ring: `firmware/src/led_ring.cpp` (tests, `busy()`), `firmware/src/head.{h,cpp}` (kop per `mode`).
  - Voorrang op de ring: tests > kalibratie > uitlijnen > `unlinked` > kompas > kop.
  - Duimknop (GPIO 3) alleen voor `button_pressed` en het stoppen van `test_gps`.
- **Simulator** (`tools/simulate_device.py`, klasse `Simulator`): willekeurige telemetrie, mode/kompas, commando's.
  Nog geen logstukken of scenario's. `tools/watch_device.py` kijkt mee en stuurt commando's.
  `tools/api_snapshot.py` vergelijkt API-antwoorden met fixtures.
- **Frontend**
  - #2: `frontend/src/views/player/ConsoleView.vue` met `data-state` (`first_quest`, `on_the_way`, `waiting`, …) en
    componenten in `frontend/src/components/player/`. Er is al `ConsoleWaiting` ("Wachten op de communicator…") en
    `consoleDisplay.ts` (`FIRST_CONTACT_ENERGY = 35`, `garbleMessage`).
  - Data: store `frontend/src/stores/console.ts` en stream `frontend/src/composables/useConsoleStream.ts`
    (`data-socket-status`).
  - Het videoscherm is een stilstaande ruis-SVG met "Geen beeld".
  - Beheermenu: routes met `meta.nav` + `navGroup: 'admin'` (`frontend/src/components/layout/useNavigation.ts`).
  - Grafieken: unovis (`frontend/src/components/devices/LiveChart.vue`). De unovis-mock staat los in
    `frontend/src/components/devices/__tests__/LivePanel.spec.ts`.
  - Geen shadcn `table`.
  - Hulpartikelen moeten bestaan voor elke route (`frontend/src/content/help/__tests__/docs.spec.ts`).
- **Gerelateerde todo's en open vragen**
  - Beantwoord in deze voorbereiding, afsluiten in de integratie: `.docs/open-vragen/rondje-log-op-sd-of-flash.md`,
    `buiten-score-zonder-uv.md`, `energie-na-eerste-contact.md`.
  - Blijft open: `aan-uit-schakelaar-communicator.md`, `knop-op-controller.md` (de duimknop krijgt deze sprint geen
    functie), `meters-op-controlescherm.md`.
  - Todo's die deze sprint raakt:
    - `.todos/firmware/src/logs-bewaren-zonder-verbinding.md`: verwant, niet in scope. Het continue log is iets
      anders dan de debuglogregels.
    - `.todos/frontend/src/test/grafiek-testhulpen-in-fundament.md`: de unovis-stub gaat in dit fundament, omdat
      #7 een grafiek krijgt.
    - `.todos/frontend/e2e/specs-onafhankelijk-maken.md`: de nieuwe e2e-spec komt in project `flows`; zie fase 3.

## Gewenste situatie

- **Flow:** stroom C en D uit `.docs/ontwerp/02-gebruikers-en-stromen.md`, met #2, #6 en #7. Stap 5 van stroom D
  ("de duimknop start het rondje") vervalt: het log loopt continu en de backend knipt de rondjes (zie besluiten).
  Na de reeks tot 100% toont #2 een eindstand; wat daarna komt is sprint 8.
- **Regels:** zie "Besluiten" (log, tijd, buiten-score, renstukken, beoordeling, reeks, eerste contact).
- **Datamodel:** `log_sessions`, `log_chunks`, `outings` en `outing_results` uit `.docs/ontwerp/04-datamodel.md`, met de
  aanvullingen uit de besluiten. Er komen geen nieuwe velden op `quests`, `players`, `guardians` of `messages`.
- **UI:**
  - #2 krijgt de standen "Log komt binnen", "Deels gehaald", "Eerste contact", "Verder opladen" en "Volledig
    opgeladen";
  - #6 Rondjes en #7 Rondje zijn nieuw;
  - het beheermenu krijgt het item "Rondjes".

## Buiten scope

- De gekalibreerde herkenning van rennen (`record_raw`, drempels) en echte rondjes als succescriterium 3/4: sprint 7.
- Licht meten met de camera (`brightness`): `.todos/firmware/src/camera-driver.md`.
- Een functie voor de duimknop, aan/uit en deep sleep (open vragen).
- Debuglogregels bewaren zonder verbinding (todo `logs-bewaren-zonder-verbinding`).
- Het verhaal met Claude na 100%: sprint 8. De grensbewaking met GPS: na de PoC.
- Het log op de microSD.

## Werkafspraken (gelden voor elke fase)

- Lees eerst `CLAUDE.md` en `.claude/rules/*.md`. **Alle code in het Engels** (identifiers, enums, comments,
  commits); alleen teksten voor de gebruiker in het Nederlands. Geen `any`, geen suppressies zonder toelichting.
- Problemen buiten de scope gaan als todo in `.todos/` (skill `todo-beheer`). Onduidelijkheden die een besluit
  vragen gaan in `.docs/open-vragen/` (skill `open-vragen`).
- **Projectbestanden:** wijzig `.claude/` (rules, skills, hooks), `CLAUDE.md` en deze werkafspraken niet; stel een
  wijziging voor in je rapport.
- **Git:**
  - De sprint draait op `sprint/6-buiten-energie`, vanaf `main`.
  - Parallelle tracks werken in een eigen worktree op `sprint-6/fase-<n>-<track>` en committen alleen daar. Alleen
    de leider merget.
  - Pushen alleen na akkoord van de gebruiker, aan het eind van de sprint.
  - Engelse conventional commits met de Co-Authored-By-regel.
  - Noem bestanden bij naam bij `git add`/`git commit`; nooit `git add -A`, `git add .` of een kale `git commit`.
- **Bestandseigendom:** een parallelle track wijzigt alleen de bestanden in zijn eigendomslijst. Gedeelde bestanden
  worden alleen in fundament of integratie gewijzigd:
  - Backend:
    - modellen, migraties, `backend/app/models/__init__.py`;
    - `backend/app/api/v1/router.py`, `backend/app/api/deps.py`, `backend/app/schemas/*.py`;
    - `backend/app/core/config.py`;
    - `backend/app/services/quest_catalog.py`, `backend/app/services/device_commands.py`;
    - `backend/tests/factories.py`, `backend/tests/conftest.py`, `backend/tests/test_roles.py`,
      `backend/tests/fixtures/log_chunks/**`.
  - Contract:
    - `contract/messages.json`, `backend/app/iot/contract.py`, `backend/app/iot/dynsec.py`;
    - `backend/tests/test_contract.py`;
    - `firmware/lib/contract/**`, `firmware/test/test_contract/**`;
    - `tools/watch_device.py`.
  - Frontend:
    - `frontend/src/router/routes.ts`, `frontend/src/types/**`;
    - `frontend/src/services/outings.ts`, `frontend/src/test/**`;
    - `frontend/src/components/ui/**`, `frontend/package.json`.
  - Docs: `docs/README.md`, `docs/configuratie.md`, `frontend/src/content/help/categories.json`.
  - Uitzondering: `firmware/platformio.ini` is van track C (alleen `FIRMWARE_VERSION`).
- Elke modelwijziging krijgt een Alembic-migratie; test hem op een testdatabase (zie "Lokaal testen").
- Na schema- of routewijzigingen: types genereren
  (`npx openapi-typescript http://localhost:<poort>/openapi.json --output src/types/schema.d.ts`).
- Controles: backend `.venv/bin/pytest` en `.venv/bin/ruff check .`; frontend `npm run lint` (draait
  `vue-tsc --build --force`), `npm run build` en `npm run test`. Voeg geen nieuwe meldingen toe.
- **Firmware** volgt de skills `esp32-development` en `device-koppeling`:
  - na elke firmwarewijziging `pio run -e dev`, `pio run -e prod`, `pio run -e ota` en `pio test -e native` (vanuit
    `firmware/`; `pio` staat in `~/.platformio/penv/bin/`);
  - de flash blijft onder 85 % van een app-partitie; na het verbinden blijft minstens 50 KB interne heap vrij;
  - modules blokkeren nooit: `begin()` plus `maintain()` op `millis()`. Schrijven naar flash gebeurt in kleine
    stappen, niet in een lus die de loop blokkeert.
- **Contract met de hand:** er is geen generator. `contract/messages.json`, `backend/app/iot/contract.py` en
  `firmware/lib/contract/` worden samen bijgewerkt (skill `device-koppeling`); `backend/tests/test_contract.py`
  controleert ze.
- **OTA naar het dev-bord:** agents mogen firmware via `appcreator flash --env ota` naar het dev-bord sturen en daarna
  zelf controleren met `tools/watch_device.py` en `GET /api/v1/devices/<id>` (`firmware`, `online`, `reset_reason`).
  Nooit via USB flashen. **Nooit `uploadfs`** zolang er een niet-gesynchroniseerd log op het bord kan staan. De
  eindtest op het apparaat doet de gebruiker (hardwarestop).
- **Simulator eerst:** elk nieuw commando of topic werkt in `tools/simulate_device.py` voordat het bord het krijgt.
- **Privacy:** de communicator logt en verstuurt nooit zijn GPS-positie. Alleen `gps_sats` en `target_distance_m`
  gaan in het log. Naar Open-Meteo gaat alleen het middelpunt van het speelveld, afgerond op twee decimalen.
- **Geheimen:** `OTA_PASSWORD` en wifi-gegevens nooit in code, docs of logs.
- **Shell in worktrees:**
  - Geen `cd x && y` of `cd x; y`, geen `git -C`, geen heredocs, geen shell-lussen (de hook
    `.claude/hooks/worktree-shell-guard.py` weigert die met uitleg).
  - Eén frontend-testbestand: `npm --prefix frontend run test -- <bestand>`.
  - Backend vanuit de root van een worktree:
    `backend/.venv/bin/pytest --rootdir=backend -c backend/pyproject.toml backend/tests`.
  - Nooit twee pytest-runs tegelijk op dezelfde testdatabase.
  - Geen pipe (`| tail`) achter een testcommando waarvan de uitkomst telt.
- **Geen zware taken naast elkaar:** e2e niet tegelijk met een commit (de pre-commit-hook draait de hele suite),
  firmware-builds of een andere testrun.
- **Processen:** stop elk proces dat je start (uvicorn, vite, browser, simulator) voordat je rapporteert en drop je
  testdatabase; noem de PID's in je rapport.
- Schrijf tests bij wat je bouwt (skill `test-engineer`); een fase is pas klaar als de controles slagen.
  Testbestanden:
  - frontend: `__tests__/<Naam>.spec.ts` naast het component;
  - backend: `backend/tests/test_<onderwerp>.py`;
  - firmware: `firmware/test/test_<lib>/test_main.cpp`.
- **Gedeelde testdata:** het voorbeeldlog `backend/tests/fixtures/log_chunks/` (fundament) is de enige bron voor het
  formaat van een logstuk. Tracks A, B en D testen ertegen; wijk je ervan af, stop dan en meld het.
- Documentatie (skill `documentatie`, "Tijdens een fase"):
  - nieuwe route → `meta.help` en een conceptartikel in `frontend/src/content/help/`;
  - nieuwe configuratievariabele → `docs/configuratie.md`;
  - nieuw CLI-commando of beheertaak → `docs/beheer.md`.

  Grenzen: hooguit 400 woorden per doc in `docs/`, hooguit 250 per hulpartikel, elk doc in de index,
  `npx prettier --check src/content/help`.
- Na elke fase schrijft de leider "Stand na fase N" in dit document en een faseverslag in deze map.
- **Poorten:** Postgres **5434**, backend **8200**, frontend **5300**; testbackends van agents **8201–8209**
  (track A 8201, B 8202, C 8203, D 8204, E 8205); end-to-end **8210/5310**; MQTT **1885**.

### Lokaal testen zonder de database van de gebruiker te raken

1. Testdatabase: `docker exec questgame-postgres createdb -U postgres questgame_<naam>_test`
   (de naam moet "test" bevatten).
2. Testbackend: `DATABASE_URL=postgresql+asyncpg://postgres:postgrespassword@localhost:5434/questgame_<naam>_test .venv/bin/uvicorn app.main:app --port <8201+>`.
3. Ruim daarna op: testbackend stoppen, `docker exec questgame-postgres dropdb -U postgres questgame_<naam>_test`.

### Commando's die de gebruiker typt (hardwarestop)

| Commando | Wat het doet | Let op |
| :--- | :--- | :--- |
| `appcreator flash --env ota` | Firmware via wifi naar het bord | Leest `OTA_PASSWORD` en `OTA_HOST` uit de `.env` in de projectroot (`firmware/scripts/ota_env.py`); macOS vraagt "Lokaal netwerk" voor de terminal |
| `appcreator flash` | Firmware via USB (als OTA niet lukt) | Wist LittleFS niet; lukt uploaden niet: BOOT ingedrukt houden en op RST drukken |
| `appcreator dev` | Alles starten met gecombineerde logs | De firmwarelogs komen via het topic `log` in de backendlogs |
| `backend/.venv/bin/python tools/watch_device.py …` | Meekijken op MQTT (log, logstukken, mode, compass, cmd) | Beheercredentials uit `.env`, worden nooit getoond |
| `backend/.venv/bin/python tools/simulate_device.py --scenario <naam>` | Een middag naspelen zonder hardware | Zie track D voor de scenario's |

Een upload van de stem (`pio run -t uploadfs`) wist ook het log: laat de communicator eerst thuis synchroniseren
(watch_device toont "alles bevestigd").

## Besluiten (afgestemd met de gebruiker)

Keuzes van de gebruiker (2026-11-07):

- **Opslag van het log:** LittleFS, op dezelfde partitie als de stem (open vraag `rondje-log-op-sd-of-flash`, optie
  2).
  - Geen nieuwe flash-indeling.
  - Afspraak: `uploadfs` alleen na een volledige synchronisatie.
  - Niet één bestand per stuk (LittleFS rekent 4 KB per bestand). De stukken staan in bestanden van hooguit 60
    stukken (één uur) plus een kleine index van het hoogste bevestigde `seq`.
  - Eis: minstens **8 uur** niet-gesynchroniseerd log past (ontwerp `03`).
  - Daarna stopt hij met loggen, knippert hij oranje en meldt hij `storage_full` (in `components` en als logregel).
    Hij overschrijft niets.
- **Activiteit op de communicator:** een **voorlopige regel** in de firmware, op het stappentempo (open vraag
  `buiten-score-zonder-uv` staat hier los van).
  - Per seconde het aantal stappen over een venster van 3 s:
    - ≥ 2,5 stappen/s → `run`;
    - ≥ 0,8 stappen/s → `walk`;
    - anders `still`.
  - De drempels staan als constanten in een pure lib met native tests. Sprint 7 vervangt de regel door de
    gekalibreerde herkenning; het logformaat blijft gelijk.
- **Buiten-score zonder licht** (open vraag `buiten-score-zonder-uv`, optie 1 zonder camera).
  - De signalen: GPS-satellieten, de thuis-wifi (zichtbaar en sterkte), en temperatuur en vocht tegenover
    Open-Meteo.
  - `lux` en `uv_index` vervallen uit ontwerp en contract.
  - Licht komt later als `brightness` (camera); de formule krijgt dan een extra term.
- **Na het eerste contact:** een **vaste reeks tot 100%** (open vraag `energie-na-eerste-contact`, optie 1). Zie
  "Reeks" hieronder.

Technische keuzes van de leider bij de voorbereiding, door de gebruiker goedgekeurd met de fasering:

- **Logstuk = één minuut**, verstuurd als JSON op het nieuwe topic `devices/<id>/log_chunk` (QoS 1, niet retained).
  Voorbeeld (~950 B, past in de uitgaande buffer van 2048 B; ~56 KB per uur):
  `{"v":1,"session_id":"3f9a1c2e","seq":12,"boot_epoch":1762500000,"start_ms":720000,"activity":"sswwrrr…",`
  `"steps":[0,1,3,…],"signals":[{"t":0,"gps_sats":7,"temp_c":12.3,"humidity":81.2,"wifi_rssi":-71,"battery_pct":88,`
  `"target_distance_m":42},…]}`.
  - Velden:
    - `activity`: precies één teken per seconde (`s`/`w`/`r`; `-` = onbekend), hooguit 60;
    - `steps`: één getal per seconde, even lang als `activity`;
    - `signals`: elke 10 s één object, `t` = seconden sinds `start_ms`.
  - Het precieze schema met grenzen legt het fundament vast in `contract/messages.json`.
  - Een stuk mag korter zijn dan 60 s: het laatste stuk voor het versturen of het afsluiten.
- **Bevestiging:** de backend publiceert per opgeslagen (of al bekend) stuk `devices/<id>/log_chunk_ack`
  (`{"v":1,"session_id":"…","seq":12}`, QoS 1, niet retained).
  - De communicator wist een stuk pas na die bevestiging.
  - Hij stuurt hooguit 4 stukken onbevestigd vooruit en stuurt na 30 s zonder bevestiging opnieuw.
  - Dubbel = zelfde `(device, session_id, seq)`: niet opnieuw opslaan, wel opnieuw bevestigen.
- **Tijd:** `session_id` wordt bij elke opstart nieuw gemaakt (8 hextekens, willekeurig).
  - De communicator verstuurt pas als NTP gelukt is. Elk stuk draagt dan `boot_epoch` (unix-seconden van de
    opstart = nu − uptime) en `start_ms` (uptime van de eerste seconde).
  - De backend rekent elke regel om naar echte tijd: `boot_epoch + start_ms/1000 + i`.
  - Stukken van een oude sessie zonder tijd (de communicator werd uitgezet voordat hij ooit wifi zag) gaan met
    `boot_epoch: null`. De backend slaat ze op en bevestigt ze, maar telt ze niet mee voor rondjes.
- **Buiten-score per minuut** (0–1; eerste formule, door track A vast te leggen in `docs/onderdelen/rondjes.md`).
  - De termen:
    - satellieten: ≥ 6 gebruikt = 1, 3–5 = 0,5, anders 0;
    - thuis-wifi: niet zichtbaar = 1, < −80 dBm = 0,5, anders 0;
    - temperatuur binnen 3 °C van Open-Meteo = 1, anders 0;
    - vocht binnen 15 %-punt = 1, anders 0.
  - Gewichten: 0,35 / 0,35 / 0,2 / 0,1. Zonder weer (Open-Meteo faalt) tellen alleen satellieten en wifi
    (0,5 / 0,5).
  - Buiten = score ≥ 0,5.
- **Rondje (`outing`):**
  - Begint bij de eerste buitenminuut.
  - Gaten van hooguit 2 binnenminuten horen erbij.
  - Is afgesloten (`closed`) na 5 binnenminuten op rij of bij een sessiewissel.
  - Een rondje van minder dan 2 buitenminuten wordt weggegooid.
  - Status `receiving` (stukken komen nog binnen, kan groeien) → `closed` → `evaluated`. Dit vervangt de naam
    `open` uit het ontwerp, omdat #7 al "Stukken komen binnen" bij `receiving` noemt.
  - `quest_id` = de opdracht die bij het begin van het rondje open stond.
- **Renstuk:** aaneengesloten `r`-seconden, waarbij gaten van hooguit 2 s (`w`/`-`) erbij horen. Het telt mee voor
  `run_intervals` als het ≥ `seconds` − 2 s duurt. Bij elkaar opgeteld in `outing_results.runs` als
  `[{start_s, duration_s}]` (seconden vanaf het begin van het rondje).
- **Beoordeling per questtype** (`outing_results.details` = lijst `{requirement, asked, measured, met}`):

  | Type | Gemeten | Gehaald | Naar rato |
  | :--- | :--- | :--- | :--- |
  | `run_intervals` | het aantal geldige renstukken | ≥ `runs` | `min(n, runs) / runs` |
  | `stand_still` | het langste `s`-stuk (gaten ≤ 2 s) | ≥ `seconds` | 0 of 1 |
  | `be_outside` | `outdoor_seconds` | ≥ `minutes × 60` | `min(1, gemeten / gevraagd)` |
  | `go_to_place` | de kleinste `target_distance_m` in het rondje | ≤ `radius_m` | 0 of 1 |

  - De energie is `round(energy_reward × fractie)`, opgeteld bij `comm_energy` (hooguit 100).
  - Fractie 1 → quest `completed`. Fractie tussen 0 en 1 → `partial`, met een vervolgopdracht (`source`
    `follow_up`, `parent_quest_id`) voor het ontbrekende deel ("Nog 1 keer rennen!") en de rest van de beloning.
  - Fractie 0 → de quest blijft `open` en er komt geen energie bij. Nooit dezelfde opdracht opnieuw (falen-besluit).
  - `POST /outings/{id}/evaluate` herberekent alleen de meting en de details van dat rondje. Energie en
    questovergangen gebeuren één keer, bij de eerste beoordeling: een herberekening verandert geen energie
    achteraf.
- **Reeks na het eerste contact** (in `quest_catalog.py`, `ONBOARDING_SERIES`). Na de eerste opdracht (30, naar
  35%), elke stap pas als de vorige `completed` is:
  1. `be_outside` 10 min, +25 → 60%: "Blijf 10 minuten buiten. Je communicator vangt dan meer signaal op."
  2. `stand_still` 30 s, +15 → 75%: "Sta 30 tellen helemaal stil. Dan kan de communicator Overzij beter horen."
  3. `run_intervals` 4× 20 s, +25 → 100%: "Ren 4 keer kort, telkens 20 tellen."
  - Bij 100% komt er een helder bericht van Wian (`template_key` `onboarding_fully_charged`, clarity 100) en geen
    nieuwe opdracht.
  - De teksten mag de game-designer later aanpassen: ze staan alleen in de catalogus.
- **Eerste contact** (zodra `comm_energy` van < 35 naar ≥ 35 gaat, één keer):
  - het maatje krijgt `revealed_at` en blijft `offline` (het "online flitsen" is een animatie op #2);
  - er komt een bericht `onboarding_first_contact` van het maatje, clarity 45, met de vaste tekst uit het ontwerp;
  - er komt een video-bericht (`kind` `video`, ruis);
  - `signal` `{"pattern":"contact","color":"<kleur van het maatje>"}` gaat naar de gekoppelde communicator(s);
  - `mode` wordt opnieuw berekend en gepubliceerd: `mode_for_energy`, `connected` vanaf 50;
  - `notify_console`.
- **`signal`** (backend → apparaat, `cmd`): `pattern` `contact` (enige waarde); `color` een van de
  elementkleuren (`fire`, `wind`, `ice`, `water`).
  - De communicator flitst 4× in die kleur (200 ms aan, 200 ms uit) en gaat terug naar wat er was.
  - Voorrang: tests > kalibratie > uitlijnen > **signal** > `unlinked` > kompas > kop.
  - Ack direct; een onbekend patroon of onbekende kleur geeft `invalid_args`.
  - Een offline communicator krijgt het commando niet (geen 503: de beoordeling gaat door; de backend logt een
    waarschuwing).
- **Dubbele commando's:** de firmware onthoudt de laatste 8 commando-id's voor alle commando's (niet alleen
  `play_phrase`) en bevestigt een herhaling zonder hem opnieuw uit te voeren.
- **`go_to_place` beoordelen:** de communicator logt `target_distance_m` in `signals` (alleen in kompasstand `target`
  met een fix). Er gaat geen positie mee.
- **Batterij onder 10%:** de communicator sluit het lopende stuk af en schrijft het weg. Daarna logt hij door tot
  5%, dan stopt het loggen (geen deep sleep in deze sprint).
- **Duimknop:** geen functie in deze sprint. In `02-gebruikers-en-stromen.md` vervalt "Buiten start de duimknop het
  rondje" (integratie).
- **Wie mag:** alle nieuwe endpoints alleen de beheerder (403 voor de speler). `GET /console` blijft voor speler en
  beheerder.
- **Firmware:** versie **0.7.0**, eigendom van track C.
- **Bewaren:** `log_chunks` 30 dagen (`LOG_KEEP_DAYS`, standaard 30), opgeruimd in dezelfde lus als de telemetrie.

## Fase 1 – Fundament (sequentieel)

**Doel**: het contract, het datamodel, de schema's, de stubs en de testdata vastleggen, zodat vijf tracks
tegelijk kunnen bouwen.

- **Contract** (skill `device-koppeling`, met de hand in alle drie):
  - In `contract/messages.json`:
    - de topics `log_chunk` (apparaat → backend, QoS 1) en `log_chunk_ack` (backend → apparaat, QoS 1);
    - het commando `signal` (`pattern`: `contact`; `color`: `fire`/`wind`/`ice`/`water`);
    - de foutcode `storage_full`;
    - de logsleutels (`activity`-tekens, `steps`, `signals` met `gps_sats`, `temp_c`, `humidity`, `wifi_rssi`,
      `battery_pct`, `target_distance_m`) met grenzen;
    - de constanten `LOG_CHUNK_MAX_SECONDS` = 60 en `LOG_CHUNK_WINDOW` = 4.
  - Spiegelen in `backend/app/iot/contract.py`: `LogChunk`, `LogChunkAck`, `SignalArgs`, `KIND_LOG_CHUNK`,
    `KIND_LOG_CHUNK_ACK`, en `log_chunk` in `DEVICE_KINDS`.
  - Spiegelen in `firmware/lib/contract/` (`contract.h`, `messages.{h,cpp}`): `buildLogChunk`, `parseLogChunkAck`,
    `CMD_SIGNAL`, `Command.signalPattern/signalColor`.
  - Tests in `backend/tests/test_contract.py` en `firmware/test/test_contract/`.
- **Broker-rechten:** `backend/app/iot/dynsec.py`: het apparaat mag `log_chunk` publiceren en abonneert op
  `log_chunk_ack`; de backend omgekeerd. Bestaande apparaten krijgen dat via `sync_device_roles`.
- **`tools/watch_device.py`:**
  - `watch` toont logstukken compact (sessie, seq, aantal seconden, hoeveel `r`);
  - `ack <id> <session> <seq>` publiceert een bevestiging;
  - `signal <id> --color wind` stuurt het commando;
  - test in `backend/tests/test_watch_device.py`.
- **Datamodel** (migratie `0008_outings`, getest op Postgres):
  - `backend/app/models/log.py`:
    - `LogSession(device_pk, session_id, boot_epoch nullable, started_at nullable, last_line_at)`, uniek
      `(device_pk, session_id)`;
    - `LogChunk(log_session_id, seq, start_ms, payload JSON, received_at)`, uniek `(log_session_id, seq)`.
  - `backend/app/models/outing.py`:
    - `Outing(device_pk, quest_id nullable SET NULL, started_at, ended_at nullable, status receiving|closed|evaluated)`;
    - `OutingResult(outing_id uniek, outdoor_seconds, steps, runs JSON, passed nullable, energy_gained,
      fraction nullable, details JSON, timeline JSON, weather_used bool)`. `timeline` = per minuut `{minute, activity: {s,w,r},
      outdoor_score}`, zodat #7 niet opnieuw rekent.
  - Relaties en cascade volgens `04-datamodel.md`; registreren in `backend/app/models/__init__.py`.
- **Instellingen** (`backend/app/core/config.py` en `docs/configuratie.md`):
  - `LOG_KEEP_DAYS` (30);
  - `OPEN_METEO_URL` (`https://api.open-meteo.com/v1/forecast`, voor tests te vervangen);
  - `OUTING_CLOSE_INDOOR_MINUTES` (5).
- **Questcatalogus** (`backend/app/services/quest_catalog.py`):
  - `ONBOARDING_SERIES` (drie stappen: type, params, beloning, instructie);
  - `FIRST_CONTACT_ENERGY = 35`;
  - de templatesleutels en vaste teksten van `onboarding_first_contact` en `onboarding_fully_charged`;
  - `follow_up_instruction(quest_type, params)`.
- **Commando's als service:** `backend/app/services/device_commands.py` met
  `send_device_command(db, iot, device, name, args) -> Command`, uit het endpoint `send_command` in `devices.py`
  gehaald (dat endpoint roept hem aan, gedrag gelijk, bestaande tests groen). Track B stuurt `signal` hiermee.
- **Schema's** (`backend/app/schemas/outing.py`):
  - `OutingListItem`, `OutingList` (`items`, `total`), `OutingRead` (met `result`, `timeline`, `chunks_received`,
    `quest`), `OutingRunRead`, `RequirementResult`;
  - `OutingMeasurement` (pydantic): het koppelpunt tussen track A en B: `outdoor_seconds`, `steps`, `runs`,
    `min_target_distance_m`, `longest_still_s`, `timeline`.
- **Uitbreiding van het controlescherm** (`backend/app/schemas/console.py`):
  - `ConsoleRead.sync` = `{receiving: bool, chunks_pending: int, last_chunk_at}`;
  - `QuestRead` krijgt `parent_quest_id`;
  - `ConsoleRead.series` = `{step, total}` of `null`;
  - `ConsoleRead.fully_charged: bool`.
- **Stubs:**
  - `backend/app/api/v1/endpoints/outings.py` (`GET /outings`, `GET /outings/{id}`, `POST /outings/{id}/evaluate`,
    501, met `responses=` uit de foutcodetabel), geregistreerd in `router.py` met `dependencies=admin`;
  - `backend/app/services/evaluation.py` met
    `async def evaluate_outing(db, iot, outing, measurement, *, first_time: bool) -> OutingResult`
    (`NotImplementedError`);
  - `backend/app/services/outings.py` met `async def measure_outing(db, outing) -> OutingMeasurement`
    (`NotImplementedError`).
- **Contracttests:**
  - `backend/tests/test_contract_outings.py` (verwacht 501, eigendom track A);
  - `backend/tests/test_contract_console.py` uitbreiden met de nieuwe velden (stub-waarden, eigendom track B);
  - `test_roles.py`: de drie outings-endpoints in `ADMIN_CALLS`.
- **Gedeelde testdata:**
  - `backend/tests/fixtures/log_chunks/`:
    - `afternoon.json`: 10 min binnen, 12 min buiten met 3 renstukken van 22 s, terug binnen 6 min;
    - `partial.json`: 2 renstukken;
    - `go_to_place.json`;
    - `no_time.json`: `boot_epoch` null.
  - Het verwachte resultaat per fixture in `expected.json`: buitenminuten, renstukken, fractie.
  - Bij de fixtures een generator `backend/tests/fixtures/log_chunks/make_fixtures.py`, die track D hergebruikt.
  - `factories.py`: `make_log_session`, `make_outing`, `log_chunk_payload(**overrides)`.
- **Frontend:**
  - Shadcn `table` installeren in `frontend/src/components/ui/table/`.
  - Types opnieuw genereren en `frontend/src/types/outing.ts` (in de index).
  - `frontend/src/services/outings.ts`: `listOutings`, `getOuting`, `evaluateOuting`.
  - Routes in `frontend/src/router/routes.ts`:
    - `/rondjes` (`outings`, `meta.nav: 'Rondjes'`, `navGroup: 'admin'`, `help: 'beheer/rondjes'`);
    - `/rondjes/:id` (`outing`, `help: 'beheer/rondje'`);
    - beide met een lege view die track E vervangt (`frontend/src/views/outings/OutingsView.vue`,
      `OutingView.vue`).
  - Conceptartikelen `frontend/src/content/help/beheer/rondjes.md` en `rondje.md`.
  - Unovis-stub naar `frontend/src/test/unovisStub.ts` (todo `grafiek-testhulpen-in-fundament`; `LivePanel.spec.ts`
    gebruikt hem).
  - Fixtures per stand in `frontend/src/test/fixtures/outings.ts` en uitbreidingen in `console.ts` (zie "Fixtures
    per stand"), met een spec die ze tegen de types controleert.
- **Docs-index:** `docs/README.md` krijgt `docs/onderdelen/rondjes.md` en `docs/onderdelen/logboek.md` (stubs).
- **Firmware:** alleen het contract (compileren en native tests); geen versieverhoging, geen OTA.
- **Hardwarecontrole na het fundament:** niet nodig voor de gebruiker. Het bestaande contract blijft werken, en de
  nieuwe topics zijn met `watch_device.py` en de simulator te testen voordat de firmware ze kent.

### Foutcodetabel

Alleen de nieuwe endpoints; 401/403 werken als altijd ("Log opnieuw in" / "Dit mag alleen de beheerder", generiek).

| Endpoint | Status | Wanneer | Wat de gebruiker ziet |
| :--- | :--- | :--- | :--- |
| `GET /outings` | 422 | `limit` > 100 of `offset` < 0 | Generieke tekst ("Controleer de invoer"); de frontend stuurt alleen geldige waarden |
| `GET /outings/{id}` | 404 | Rondje bestaat niet | `messages: {404: 'Dit rondje bestaat niet meer.'}` met "Terug naar Rondjes" |
| `POST /outings/{id}/evaluate` | 404 | Rondje bestaat niet | `messages: {404: 'Dit rondje bestaat niet meer.'}` (toast) |
| `POST /outings/{id}/evaluate` | 409 | Status `receiving` | `messages: {409: 'Dit rondje loopt nog. Wacht tot alle stukken binnen zijn.'}` (toast); de knop staat dan ook uit |
| `POST /outings/{id}/evaluate` | 200 | Gelukt | Toast "Opnieuw berekend"; antwoord = `OutingRead` |
| MQTT `log_chunk` | — | Ongeldig stuk | Geen ack; waarschuwing in de backendlog (zoals andere ongeldige berichten) |
| Open-Meteo faalt (10 s) | — | Geen weer | Geen fout: score zonder weer; #7 toont "Zonder weergegevens berekend" (`result.weather_used = false`) |

### Bijwerkmomenten

| Moment | Bestand en functie | Eigenaar |
| :--- | :--- | :--- |
| Stuk ontvangen → opslaan, ack publiceren, rondjes bijwerken | `iot/handlers.py` → `services/log_sync.py` `store_chunk`, `publish_chunk_ack` | A |
| Hub-event `{"type":"outing","outing_id","status","chunks_received"}` op `/devices/stream` | `services/log_sync.py` na elk opgeslagen stuk | A |
| `notify_console` bij het begin (`sync.receiving` wordt true) en einde van het binnenkomen | `services/log_sync.py` | A |
| Rondje `closed` → `measure_outing` → `evaluate_outing(first_time=True)` | `services/outings.py` `close_outing` | A roept, B bouwt `evaluate_outing` |
| Energie, quest-status, vervolg/reeks, eerste contact, `signal`, `publish_mode`, `publish_compass`, `notify_console` | `services/evaluation.py`, `services/first_contact.py` | B |
| `POST /outings/{id}/evaluate` → `measure_outing` + `evaluate_outing(first_time=False)` | `endpoints/outings.py` | A |
| Opruimen van `log_chunks` | `iot/service.py` `_prune_loop` (`prune_log_chunks`) | A |
| Reset onboarding: wachters/berichten/quests weg (bestond); rondjes blijven | `services/onboarding.py` (ongewijzigd) | — |

### Gedeelde weergaveregels

- Duur in #6/#7: `m:ss` onder een uur, `u:mm` daarboven; tijd buiten in hele minuten, afgerond naar beneden.
- Buiten-score in de tijdlijn: met 2 decimalen in de API; de frontend toont `≥ 0,5` als "buiten".
- Sortering #6: `started_at` aflopend, bij gelijke stand `id` aflopend; paginering `limit` 20.
- Energie altijd een geheel getal 0–100; `energy_gained` kan 0 zijn.
- `activity` in de tijdlijn: per minuut het aantal seconden `s`/`w`/`r` (som ≤ 60; ontbrekende seconden tellen niet).

### Realtime per stap

| Stap in "Klaar als" | Event | Afzender → ontvanger |
| :--- | :--- | :--- |
| #2 toont "Log komt binnen" | `{"type":"console"}`, daarna `GET /console` met `sync.receiving` | A → `/console/stream` → `useConsoleStream` |
| #2 toont deels gehaald / eerste contact / volgende opdracht | `{"type":"console"}` na de beoordeling | B → `/console/stream` |
| #7 telt "Stukken komen binnen (N)" en wordt `closed`/`evaluated` | `{"type":"outing",…}` op `/devices/stream` | A → nieuw composable van E (`data-socket-status` op #7) |
| #6 krijgt een nieuw rondje | idem; #6 herlaadt de eerste pagina | A → E |

### Navigatie per scherm

- "Rondjes" in het beheermenu (via `meta.nav`): fundament.
- Vanuit #7 terug naar #6 en vanuit #9 Apparaten een link "Rondjes van dit apparaat" (`/rondjes?device=<id>`):
  track E (de link in #9 hoort bij E, zie eigendom).

### Fixtures per stand

- **#6:** `outingsEmpty`, `outingsPage` (3 rondjes: `evaluated` gehaald, `evaluated` deels, `closed` zonder quest).
- **#7:** `outingEvaluated` (run_intervals 3/3), `outingPartial` (2/3), `outingReceiving` (12 stukken),
  `outingNoWeather`.
- **#2:**
  - `consoleReceiving` (`sync.receiving`);
  - `consolePartial` (open quest `follow_up` met `parent_quest_id`, energie 25);
  - `consoleFirstContact` (energie 35, wind onthuld, ongelezen `onboarding_first_contact`, serie-opdracht 1 open);
  - `consoleSeriesStep2`;
  - `consoleFullyCharged` (100, geen quest, `fully_charged`).

### Te beslissen in fase 1

- De precieze grenzen per logsleutel in het contract (bijv. `temp_c` −40…85).

## Stand na fase 1 (Fundament) – klaar

Commits `0ab661f`…`4fbceb8` op `sprint/6-buiten-energie`. Controles op `4fbceb8`: pytest 1044 groen, ruff groen,
frontend lint/build/test (619) groen, firmware dev/prod/ota en native (98) groen (flash 18,1 %).

### Besluiten

- **Gat van 3–4 binnenminuten** (herzien in fase 1, leider): het rondje eindigt bij de laatste buitenminuut en wordt
  `closed` zodra er na meer dan 2 binnenminuten weer een buitenminuut komt; die buitenminuut begint een nieuw rondje.
  Na 5 binnenminuten op rij sluit het ook zonder nieuwe buitenminuut.
- Contractgrenzen (Te beslissen in fase 1): `session_id` `^[0-9a-f]{8}$`; `boot_epoch` 1700000000…2147483647 of
  `null` (sleutel verplicht); `start_ms` uint32; `activity` `^[swr-]{1,60}$`; `steps` 0…15 per seconde, even lang;
  `signals` hooguit 6, `t` oplopend en < lengte. Signaalsleutels optioneel: `gps_sats` 0…50, `temp_c` −40…85,
  `humidity` 0…100, `wifi_rssi` −127…−1 of `null` (= gezocht, niet zichtbaar; ontbreekt = niet gemeten),
  `battery_pct` 0…100, `target_distance_m` 0…100000. Constanten `LOG_CHUNK_MAX_SECONDS` 60, `LOG_CHUNK_WINDOW` 4,
  `LOG_CHUNK_RESEND_AFTER_S` 30, `LOG_SIGNAL_INTERVAL_S` 10, `LOG_CHUNK_MAX_SIGNALS` 6, `ACTIVITY_CODES` `"swr-"`.

### Datamodel

- Migratie `0008_outings`. `backend/app/models/log.py`: `LogSession` (`session_id` String(36), `boot_epoch`
  BigInteger), `LogChunk` (`start_ms` BigInteger, `payload` = ruwe JSON, `received_at` met index; geen
  `created_at`/`updated_at`). `backend/app/models/outing.py`: `Outing` (+ `log_session_id` nullable SET NULL,
  index `(device_pk, started_at)`), `OutingResult` (`fraction`, `timeline`, `weather_used`). `Device.log_sessions`,
  `Device.outings` (cascade via de database).

### Backend

- Contract: `LogChunk`, `LogSignal` (`home_wifi_visible`), `LogChunkAck`, `SignalArgs`, `KIND_LOG_CHUNK(_ACK)`,
  `LOG_CHUNK_ACK_QOS/RETAIN` in `backend/app/iot/contract.py`. De handler valideert een `log_chunk` en publiceert
  voorlopig alleen een event `{"type":"log_chunk",…}` (track A vervangt dit). **Sla de ruwe payload op**, geen
  `model_dump`.
- `backend/app/services/device_commands.py`: `send_device_command(db, iot, device, name, args) -> Command`
  (`UnknownCommandError`/`InvalidCommandArgsError` vóór opslaan; `BrokerUnavailable` → commando `failed` en
  opnieuw opgegooid; controleert `device.online` niet).
- Stubs: `services/outings.py` `measure_outing(db, outing) -> OutingMeasurement`; `services/evaluation.py`
  `evaluate_outing(db, iot, outing, measurement, *, first_time) -> OutingResult`; `endpoints/outings.py`
  (`list_outings`, `get_outing`, `reevaluate_outing`; constanten `OUTING_NOT_FOUND`, `OUTING_RECEIVING`; `limit`
  20/max 100, filter `device`).
- `quest_catalog.py`: `ONBOARDING_SERIES` (`SeriesStep`), `series_step(type, params) -> int|None`,
  `FIRST_CONTACT_ENERGY`, `MAX_COMM_ENERGY`, `FIRST_CONTACT_TEMPLATE/_TEXT/_CLARITY` (45),
  `FIRST_CONTACT_VIDEO_TEMPLATE` (`onboarding_first_contact_video`, `first_contact_video_text(name)`),
  `FULLY_CHARGED_TEMPLATE/_CLARITY`, `fully_charged_text(name)`, `follow_up_instruction(type, params)` (alleen
  `PARTIAL_QUEST_TYPES`). Let op: `BeOutsideParams` vereist minimaal 5 minuten.
- Instellingen `LOG_KEEP_DAYS`, `OPEN_METEO_URL`, `OUTING_CLOSE_INDOOR_MINUTES`.
- Testdata `backend/tests/fixtures/log_chunks/`: `afternoon`, `partial`, `one_run`, `go_to_place`, `no_time`,
  `expected.json` (weer 12 °C/80 %), `make_fixtures.py` (`Session(...).minutes()/.put()/.run()/.target()/.chunks()`,
  alleen stdlib), gecontroleerd door `test_log_chunk_fixtures.py`. Factories: `log_chunk_payload`,
  `make_log_session`, `make_outing`, `load_log_chunks`, `load_expected_outings`.

### API

- `GET /outings`, `GET /outings/{id}`, `POST /outings/{id}/evaluate` (501, admin). Schema's in
  `schemas/outing.py`: `OutingListItem` (`run_count`, `device_id`, `device_name`), `OutingList`, `OutingRead`
  (`timeline`, `chunks_received`, `result`, `quest`), `OutingRunRead`, `Requirement`, `RequirementResult`,
  `TimelineMinute`, `ActivityCounts`, `OutingMeasurement` (+ `weather_used`; `runs` = alle renstukken, B filtert).
- `ConsoleRead.sync` (`ConsoleSync`), `.series` (`ConsoleSeries`), `.fully_charged`; `QuestRead.parent_quest_id`
  (stubwaarden in `build_console_read`).

### Frontend

- `components/ui/table/`, `types/outing.ts` (incl. `OutingEvent`), `services/outings.ts`, routes `/rondjes`,
  `/rondjes/:id` met lege `views/outings/OutingsView.vue`/`OutingView.vue`, help `beheer/rondjes.md`, `rondje.md`.
- Fixtures `test/fixtures/console.ts` (`consoleReceiving`, `consolePartial`, `consoleFirstContact`,
  `consoleSeriesStep2`, `consoleFullyCharged`, …) en `test/fixtures/outings.ts`. Unovis-stub:
  `vi.mock('@unovis/vue', () => import('@/test/unovisStub'))` (incl. `VisStackedBar`).

### Firmware

- `firmware/lib/contract/`: `buildLogChunk` (0 bij structurele fout; signaalwaarde buiten grenzen wordt
  weggelaten), `LogChunk`, `emptyLogSignal(t)`, `LOG_WIFI_NOT_VISIBLE`/`LOG_WIFI_NOT_MEASURED`,
  `LOG_CHUNK_PAYLOAD_SIZE` 1536, `parseLogChunkAck`, `isSessionId`, `Command.signalPattern/signalColor`,
  `isSignalColor`. Versie ongewijzigd (0.6.2).

### Todo's

- `.todos/frontend/src/test/grafiek-testhulpen-in-fundament.md`: deels afgerond (unovis-stub), rest blijft open.

### Nog open

- `tools/README.md` mist `watch_device` `log_chunk`/`ack`/`signal`: track D.

## Fase 2 – Tracks (parallel)

**Doel**: de vijf onderdelen tegelijk bouwen tegen het contract en de fixtures uit fase 1.

### Track A – Backend: log ontvangen en rondjes

- Eigendom: `backend/app/iot/handlers.py`, `backend/app/iot/service.py`, `backend/app/services/log_sync.py`,
  `backend/app/services/outings.py`, `backend/app/services/outdoor_score.py`, `backend/app/services/weather.py`,
  `backend/app/api/v1/endpoints/outings.py`, `backend/tests/test_log_sync.py`, `backend/tests/test_outings.py`,
  `backend/tests/test_outdoor_score.py`, `backend/tests/test_weather.py`, `backend/tests/test_contract_outings.py`,
  `backend/tests/test_handlers_log_chunk.py`, `docs/onderdelen/rondjes.md`, `docs/onderdelen/logboek.md`
- Werk:
  - `store_chunk`: sessie zoeken of maken, dubbel herkennen, `boot_epoch` zetten of aanvullen, ack via de broker.
  - Rondjes afleiden per sessie, ook incrementeel: een nieuw stuk kan een `receiving`-rondje verlengen of sluiten.
  - De buiten-score met het weer uit `weather.py`: Open-Meteo per uur, met cache per uur en speelveld, 10 s timeout.
  - `measure_outing`, `close_outing`, de endpoints en `prune_log_chunks`.
- Tests: tegen `fixtures/log_chunks/*` en `expected.json`, dubbele stukken, stukken in willekeurige volgorde, sessie
  zonder tijd, Open-Meteo faalt (`respx`).
- Gebruik `evaluate_outing` alleen via het koppelpunt; mock het in je tests.

### Track B – Backend: beoordelen, energie en eerste contact

- Eigendom: `backend/app/services/evaluation.py`, `backend/app/services/first_contact.py`,
  `backend/app/services/console.py`, `backend/tests/test_evaluation.py`, `backend/tests/test_first_contact.py`,
  `backend/tests/test_console.py`, `backend/tests/test_contract_console.py`, `docs/onderdelen/onboarding.md`
- Werk:
  - `evaluate_outing`: beoordeling per type volgens de tabel, energie naar rato (hooguit 100), `completed`/`partial`
    met vervolgopdracht, de volgende stap uit `ONBOARDING_SERIES`, het eerste contact en 100% (één keer, via
    `template_key`).
  - `signal` via `send_device_command` (offline → alleen een waarschuwing).
  - `publish_mode` en `publish_compass` na de commit; `notify_console`.
  - `first_time=False` verandert geen energie of quests.
  - `build_console_read`: `sync`, `series`, `fully_charged`, `parent_quest_id`.
- Tests: elk questtype, deels → vervolg → gehaald, 30 → 35 met contact precies één keer, de reeks tot 100,
  herberekening zonder energie, geen open quest (`passed` null, geen energie).

### Track C – Firmware 0.7.0: continu log

- Eigendom: `firmware/src/log_store.{cpp,h}`, `firmware/src/log_sync.{cpp,h}`, `firmware/src/fs.{cpp,h}`,
  `firmware/src/main.cpp`, `firmware/src/commands.{cpp,h}`, `firmware/src/mqtt_link.{cpp,h}`,
  `firmware/src/led_ring.{cpp,h}`, `firmware/src/head.h`, `firmware/src/sensors.{cpp,h}`, `firmware/src/voice.cpp`,
  `firmware/src/components.{cpp,h}`, `firmware/lib/activity/**`, `firmware/lib/log_format/**`,
  `firmware/test/test_activity/**`, `firmware/test/test_log_format/**`, `firmware/test/test_head/**`,
  `firmware/platformio.ini`, `docs/onderdelen/firmware.md`
- Werk:
  - `fs`: LittleFS één keer lezen/schrijven mounten (de stem gebruikt hem mee).
  - `lib/activity`: de voorlopige regel (pure functie, native tests).
  - `lib/log_format`: een minuut opbouwen, serialiseren, de grenzen bewaken (native tests met het voorbeeld uit
    `backend/tests/fixtures/log_chunks/afternoon.json`).
  - `log_store`: bestanden per uur, index van bevestigd, opruimen, ≥ 8 uur ruimte, `storage_full` met oranje
    knipperen (ring).
  - `log_sync`: na NTP versturen met een venster van 4 en opnieuw versturen na 30 s; acks verwerken.
  - Abonneren op `log_chunk_ack` (`mqtt_link`).
  - `target_distance_m` in de signals.
  - `signal contact` op de ring (voorrang zie besluiten).
  - Dubbele commando-id's voor alle commando's herkennen.
  - Batterij onder 10%.
- Controle: zelf via OTA op het dev-bord.
  - `watch_device.py watch` toont stukken en bevestigingen terwijl de backend draait (de echte backend van track A
    is er nog niet; bevestig met `watch_device.py ack` of met de backend uit het fundament plus een eigen tijdelijke
    ack-test).
  - Wifi uit en aan (router of `watch_device`): na herverbinding komen de gemiste stukken.
  - `signal` laat de ring flitsen.
  - Noteer heap en flashgebruik.

### Track D – Simulator: logstukken en scenario's

- Eigendom: `tools/simulate_device.py`, `tools/sim_scenarios.py`, `tools/README.md`, `backend/tests/test_simulator.py`,
  `backend/tests/test_sim_scenarios.py`
- Werk:
  - Het simulatorlog in exact het formaat van de fixtures (hergebruik `make_fixtures.py`).
  - `--scenario full|partial|first_contact_series|go_to_place|no_time`: een middag met tijden in het verleden,
    versneld verstuurd (`--speed`).
  - Venster en opnieuw versturen zoals de firmware; `--drop-after N` om een wegvallende verbinding na te spelen.
  - `signal` beantwoorden (ack en een logregel "flitst 4× lavendel").
  - `log_chunk_ack` verwerken.
- Tests: een scenario levert dezelfde stukken als de fixture; opnieuw versturen na een weggevallen ack.

### Track E – Frontend: #6, #7 en de nieuwe standen van #2

- Eigendom: `frontend/src/views/outings/**`, `frontend/src/components/outings/**`,
  `frontend/src/composables/useDeviceStream.ts`, `frontend/src/views/player/ConsoleView.vue`,
  `frontend/src/components/player/**`, `frontend/src/stores/console.ts`,
  `frontend/src/views/devices/DeviceDetailView.vue` (alleen de link "Rondjes van dit apparaat"),
  `frontend/src/content/help/beheer/rondjes.md`, `frontend/src/content/help/beheer/rondje.md`,
  `frontend/src/content/help/speler/controlescherm.md`, `frontend/e2e/player-screens.spec.ts`
- Werk:
  - #6: tabel met paginering, lege stand en filter `?device=`.
  - #7:
    - resultaat per eis;
    - tijdlijn met unovis: gestapelde balken s/w/r per minuut en een lijn voor de buiten-score;
    - renstukken;
    - "Opnieuw berekenen" (uit bij `receiving`);
    - live via `/devices/stream` (`useDeviceStream` als er nog geen gedeeld composable is; check eerst
      `DeviceDetailView`) met `data-socket-status`.
  - #2:
    - "Log komt binnen" (`sync.receiving`);
    - "Deels gehaald" met de melding "Nog 1 keer rennen!";
    - "Eerste contact": Wian flitst een paar keer online, het videoscherm ruist ~3 s met "Beeldoproep van Wian…
      verbinding verbroken", het halve bericht verschijnt;
    - de actieknop "Verder opladen";
    - "Volledig opgeladen".

    De animaties respecteren `prefers-reduced-motion`. `data-state` per stand: `receiving`, `partial`,
    `first_contact`, `charging`, `fully_charged`.
  - Teksten volgens `06-schermen.md`; fouten volgens de foutcodetabel; design guard groen.

## Stand na fase 2 (Tracks) – klaar

Gemerged op `sprint/6-buiten-energie` in de volgorde A (`bb3096f`), B (`5953535`), D, E, C (`c93cca7`). Controles
na de laatste merge: pytest 1271 groen, ruff (backend + tools) groen, frontend lint/build/test (654) groen, firmware
dev/prod/ota groen (flash 18,3 %, RAM 20,4 %), native 115/115.

### Besluiten

- **`quest_id` van een rondje** (herzien in fase 2, leider): de open opdracht van de gekoppelde speler op het moment
  dat de rij wordt aangemaakt, zonder vergelijking met `quests.created_at` (de simulator stuurt tijden in het
  verleden).
- **Stilte sluit een rondje** (track A): een sessie met een `receiving`-rondje sluit met `final=True` als het laatste
  stuk > 10 min geleden binnenkwam (`RECEIVING_IDLE_MINUTES` in `log_sync.py`, taak `_idle_outings_loop` elke 60 s).
  Een sessiewissel (latere `boot_epoch`) sluit oudere `receiving`-rondjes. Een rondje van < 2 buitenminuten krijgt
  nooit een rij.
- **Buiten-score** (track A): een term zonder waarde valt weg en de rest wordt naar 1 opgeschaald; `wifi_rssi` ontbreekt
  = niet gemeten, `null` = niet zichtbaar (1). Minuutscore = gemiddelde, afgerond op 2 decimalen; ≥ 0,5 op de
  afgeronde waarde. Weer: `PlayArea.center_*` van het eerste speelveld; met `EXTERNAL_FIXTURES_DIR` altijd zonder weer.
- **Beoordeling** (track B): energie half naar boven afgerond; deels gehaald levert hooguit beloning − 1. Vervolg bij
  `be_outside`: `max(5, ceil(ontbrekend/60))` minuten. Geen reeksstap na een testopdracht. Herberekening past
  `fraction`/`passed` aan, nooit `energy_gained`.
- **Eerste contact** (B, E): videobericht (clarity 0) vóór het halve bericht; `signal` alleen naar online
  communicators. #2 toont het eerste contact zolang `onboarding_first_contact` ongelezen is; "Verder opladen" markeert
  beide berichten gelezen.
- **Firmware** (track C): `fs.{h,cpp}` heet `flash_fs.{h,cpp}` (botst op macOS met `FS.h`; toegestaan buiten de lijst).
  Stukken zijn een volle minuut, behalve bij batterij < 10 % of een loopgat > 2 s. `storage_full` op onderdeel
  `storage`; drempel < 64 KB vrij of 24 wachtende sessies. ~16 KB per uur (> 200 uur ruimte).

### Backend

- `services/log_sync.py`: `store_chunk`, `publish_chunk_ack`, `handle_log_chunk`, `close_idle_outings`,
  `sync_state(db, device_pk) -> SyncState(receiving, chunks_received, last_chunk_at)`, `prune_log_chunks`.
- `services/outings.py`: pure `lines_from_chunks`, `build_minutes`, `cut_outings`, `stretches`, `measure_lines`; met db
  `measure_outing`, `chunks_received`, `publish_outing_event`, `close_outing`, `update_outings`.
- `services/outdoor_score.py`, `services/weather.py` (`weather_client`, cache per uur, 300 s na een fout).
- `services/evaluation.py` (`evaluate_outing`), `services/first_contact.py` (`write_first_contact`,
  `send_contact_signal`), `services/console.py` (`sync`, `series`, `fully_charged`, `root_quest`).
- `iot/handlers.py` `handle_device_message(..., iot=None)`; `iot/service.py` geeft `iot=self`, prune + idle-loop.
- Events op `/devices/stream`: `{"type":"outing","device_id","outing_id","status","chunks_received"}` en
  `{"type":"log_chunk",…,"duplicate"}`.

### Frontend

- #6 `views/outings/OutingsView.vue`, #7 `OutingView.vue` (`data-state`, `data-socket-status`),
  `components/outings/OutingTimeline.vue`, `outingDisplay.ts`; `useDeviceStream(onEvent, {onOuting, onReconnect})`
  met `status`; #2 `data-state` `receiving`/`partial`/`first_contact`/`charging`/`fully_charged`,
  `components/player/ConsoleVideo.vue`, `useFirstContact.ts`; link `device-outings-link` op #9.

### Simulator

- `tools/sim_scenarios.py`, `tools/simulate_device.py --scenario full|partial|first_contact_series|go_to_place|no_time
  [--step N] [--speed 0] [--exit-when-done] [--drop-after N] [--log-store <pad>] [--clear-log]`; wacht op
  "Scenario klaar: alle stukken bevestigd." / exit 0.

### Firmware 0.7.0

- `flash_fs`, `log_store`, `log_sync`, `lib/activity`, `lib/log_format` (record 220 B met CRC16, `/log/<sessie>_<n>.bin`,
  `/log/index.bin`), `signal` op de ring, laatste 8 commando-id's. **Niet op hardware getest** (dev-bord offline).

### Nog open (voor fase 3)

1. `chunks_pending` (B, `console.py`) en `chunks_received` (A) tellen verschillend: B laten rekenen met
   `log_sync.sync_state` zodat #2 en #7 hetzelfde getal tonen.
2. `backend/tests/conftest.py`: autouse-fixture die `weather_client` op een 503-`MockTransport` zet (geen echte
   Open-Meteo in tests).
3. `docs/beheer.md`: de simulatorscenario's (tekst in het verslag van track D).
4. `frontend/src/test/`: `FakeWebSocket.emit` ook `OutingEvent` laten accepteren; specs van E daarop omzetten.
5. `firmware/src/compass.{h,cpp}`: `compass::calibrating()`/`aligning()` toevoegen en in `commands.cpp` gebruiken in
   plaats van de eigen bijgehouden stand.
6. Screenshots van #2 (nieuwe standen), #6 en #7 op 390 en 1280 px, licht en donker.
7. Ontwerp `06`: #2 "Log komt binnen…" in plaats van "Wachten op de communicator…".
8. Een `receiving`-rondje dat bij herberekening vervalt wordt stil verwijderd (geen event): todo.

## Fase 3 – Integratie (sequentieel)

**Doel**: tracks samenvoegen, types genereren, fixtures tegen echte antwoorden controleren, de stromen end-to-end
testen en het ontwerp bijwerken.

- **Mergen** in deze volgorde, met controles na elke stap:
  1. A, daarna B (B vult het koppelpunt van A in): pytest en ruff;
  2. D;
  3. E: lint, build en test;
  4. C: pio dev/prod/ota/native en `test_contract.py`.
- **Types en fixtures:**
  - types opnieuw genereren;
  - nieuw scenario `tools/snapshots/outings.json`: de speler koppelen, het simulatorscenario afspelen, de antwoorden
    van `/outings` en `/console` opslaan;
  - `tools/api_snapshot.py … --compare frontend/src/test/fixtures/outings.ts` (en `console.ts`).
- **E2E** (`frontend/e2e/outings.spec.ts`, project `flows`, met de simulator en mosquitto; `support/simulator.ts`
  krijgt `--scenario`). Gedeelde staat: de spec koppelt de enige speler en ruimt op met `reset-onboarding`, net als
  `compass.spec.ts`; hij draait na `compass` en vóór `onboarding` (alfabetisch: hernoem of orden expliciet).
  1. Koppelen via #10 → #2 eerste opdracht.
  2. Scenario `partial` → #2 "Deels gehaald" en 25% → #6 toont het rondje → #7 toont 2/3.
  3. Scenario met 1 renstuk → #2 "Eerste contact" (wind onthuld, bericht met ▒) → "Verder opladen" toont stap 1 uit de
     reeks.
  4. "Opnieuw berekenen" op #7 verandert de energie niet.
  5. Een rondje dat nog binnenkomt: "Opnieuw berekenen" faalt volgens de foutcodetabel.
- **Ontwerp bijwerken:**
  - `01-doel.md`: buiten-score zonder licht;
  - `02`: de duimknop vervalt bij stap 5;
  - `03`: het logformaat, `log_chunk`/`log_chunk_ack`, `signal`, de voorrang op de ring, de opslag, `lux`/`uv_index`
    weg;
  - `04`: de velden van `log_sessions`/`outings`/`outing_results` en de status `receiving`;
  - `05`: de foutcodes;
  - `06`: de standen van #2 en #7.
- **Afsluiten:**
  - De drie open vragen afsluiten met het besluit (skill `open-vragen`).
  - Hardwarechecklist voor de gebruiker (zie hieronder).

## Stand na fase 3 (Integratie) – klaar, op de hardwarestop na

Commits `23d4228`…`39c86ac`. Controles op `39c86ac`: pytest 1275, ruff, frontend lint/build/test (654), e2e 35/35,
firmware dev/prod/ota en native 115/115 – alles groen.

### Besluiten

- **`sync.receiving`** (herzien in fase 3): alleen waar als er een rondje `receiving` is. "Een stuk in de laatste
  3 minuten" viel weg: de communicator stuurt thuis elke minuut een stuk, dus #2 bleef anders altijd op "Log komt
  binnen…". `chunks_pending` komt uit `log_sync.sync_state` (gelijk aan #7).
- **Simulator:** `retime` verschuift in hele minuten (anders knipt de backend per klokminuut soms 4 i.p.v. 5
  binnenminuten en bleef een rondje `receiving`).

### Backend en tools

- `conftest.py`: autouse `weather_offline` (Open-Meteo 503 in alle tests).
- `tools/api_snapshot.py`: setup-/teardownstap `run`; scenario `tools/snapshots/outings.json`.

### Frontend

- `FakeWebSocket.emit` accepteert `OutingEvent`, plus `emitRaw`. `OutingEvent.device_id`.
- E2E `frontend/e2e/outings.spec.ts` (project `flows`, na compass); `onboarding.spec.ts` in nieuw project
  `flows-last`. `support/simulator.ts` `runScenario`.
- Mobiel: questknop mag over twee regels; #6 toont Duur/Opdracht vanaf `md`, Tijd buiten vanaf `sm`.

### Firmware

- `compass::calibrating()`/`aligning()`; `commands.cpp` gebruikt ze. Versie 0.7.0, via OTA op het dev-bord: logstukken
  elke minuut met ack, `signal` geeft ack, heap ~223 KB.

### Ontwerp en open vragen

- Ontwerp 01–06 bijgewerkt (`499025b`). Open vragen `rondje-log-op-sd-of-flash`, `buiten-score-zonder-uv`,
  `energie-na-eerste-contact` gesloten (`2a6f39f`).

### Todo's

- Nieuw: `.todos/backend/app/services/vervallen-rondje-melden.md`, `.todos/tools/scenariostappen-na-elkaar-in-de-tijd.md`.

### Nog open

- Niets. Hardwarestop gedaan op 2026-11-14 (zie hieronder).

### Hardwarestop (gebruiker, na fase 3)

1. `appcreator dev` draait; `appcreator flash --env ota` zet 0.7.0 op de communicator (`GET /devices/<id>` toont
   `firmware` 0.7.0).
2. Koppelen of reset op #8, zodat de eerste opdracht open staat.
3. Thuis 2 minuten binnen laten liggen. Daarna met alleen de communicator naar buiten: ~3 minuten lopen en 3× 20
   tellen rennen (tel hardop of gebruik een stopwatch), en weer naar binnen.
4. Binnen ~5 minuten: #7 toont "Stukken komen binnen", daarna het rondje met de renstukken. #2 toont de nieuwe
   energie. Is de opdracht gehaald (35%), dan flitst de kop lavendel.
5. Meld wat je zag: het aantal renstukken in #7 tegenover wat je deed, en de buitenminuten.

**Uitkomst (2026-11-14):** afgerond. Het rondje op echte hardware kwam door, maar het was niet inzichtelijk genoeg wat er
precies geregistreerd werd. Daarvoor is sprint 6b (Metingen, [`../sprint-6b-metingen/bouwplan.md`](../sprint-6b-metingen/bouwplan.md)) opgezet.
