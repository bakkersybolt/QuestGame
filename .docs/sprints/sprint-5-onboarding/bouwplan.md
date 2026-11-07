# Sprint 5 – Onboarding: bouwplan

Overdrachtsdocument voor de fases van sprint 5. De sprint wordt uitgevoerd door een leider-agent die de fases aan
subagents geeft (skill `sprint-plan`, mode 4). Start met: *"/sprint-plan uitvoeren sprint 5"*.

Plakken uit [`overzicht.md`](../overzicht.md): 23 Communicator verbinden, 24 Controlescherm, 25 Computerstem,
26 Kaart voor de speler. Verslagen per fase en van de sprint staan in deze map.

Bronnen: het onboardingbesluit [`.docs/game-design/brainstorm/onboarding/besluit.md`](../../game-design/brainstorm/onboarding/besluit.md),
het ontwerp in `.docs/ontwerp/` (herzien 2026-11-07) en de mockups in [`mockups/`](mockups/) (kopie van het canvas
"Onboarding schermen", https://claude.ai/artifact/AcxifNp9pjSyaUuSBrvXPw, versie van 2026-10-30).

## Doel van de sprint

Een kind vindt de communicator, hoort "Niet verbonden. Log in.", scant de QR-code, tikt de code van 4 cijfers en
komt op het controlescherm: vier offline wachters, de meters, 5% communicatie-energie en de eerste opdracht "Laad op
door buiten te rennen". De kop gaat van rood knipperen naar rustig grijs en de stem zegt "Verbonden. Energie laag."
Het kind kan ook zijn erf op de kaart bekijken. De beheerder kiest de code, ziet de koppeling en kan de onboarding
opnieuw starten.

**Klaar als**: stroom D uit `.docs/ontwerp/02-gebruikers-en-stromen.md`, stap 1–5, werkt van begin tot eind:
met de simulator in een e2e-test, en op de FireBeetle (stop 2). Na "Onboarding opnieuw starten" (#8) kan dezelfde
stroom opnieuw. Stroom C (buiten, energie, eerste contact) is sprint 6.

## Huidige situatie

- **Inloggen:** één wachtwoord, cookie `questgame_session` = `<verloopmoment>.<hmac>` (`backend/app/core/security.py`:
  `make_session_token`, `verify_session_token`, `login_throttle`); `require_auth` op elke router behalve `/health`
  en `/auth/*` (`backend/app/api/deps.py`, `backend/app/api/v1/router.py`); WebSockets controleren zelf
  (`websocket_authenticated`, sluitcode 4401). Geen rollen.
- **Apparaten:** `backend/app/models/device.py` (`devices`, `telemetry`, `commands`), endpoints in
  `backend/app/api/v1/endpoints/devices.py`, MQTT in `backend/app/iot/` (`broker.publish(…, retain=)` bestaat,
  `dynsec.device_acls`: een apparaat leest alleen zijn eigen `cmd`). Broker-rechten van bestaande apparaten worden
  bij het opstarten bijgewerkt.
- **Contract:** `contract/messages.json` met topics `telemetry`, `status`, `info`, `log`, `ack`, `cmd`, `live`,
  `components`, `diag`; commando's `blink`, `ping`, `live`, `test_led_ring`, `test_speaker`, `test_gps`, `diag`.
  Gegenereerde code: `backend/app/iot/contract.py`, `firmware/lib/contract/`.
- **Spelerdata:** er is nog geen tabel `players` (de oude plak 13 is nooit gebouwd). Laatste migratie: `0005_device_components`.
- **Firmware:** `led_ring` (8× SK6812, alleen tests), `audio` (MAX98357, alleen een testtoon), `mqtt_link` abonneert
  alleen op `cmd`, `status_led` voor de ingebouwde led. De flash heeft een partitie `spiffs` van ± 3,9 MB
  (`firmware/partitions_16MB.csv`), maar `platformio.ini` zet `board_build.filesystem` nog niet.
- **Tools:** `tools/provision_device.py` (`--name`, `--port`, `--wifi-ssid`, `--wifi-password`, `--api`; geen code);
  `tools/simulate_device.py` (alle huidige commando's, geen `mode`).
- **Frontend:** `/` is het tijdelijke `AdventureView.vue`; `LoginView.vue` (#1); `stores/auth.ts` zonder rol;
  `router/guard.ts` kent alleen ingelogd/niet; `App.vue` toont altijd de bovenbalk. Playwright-e2e in
  `frontend/e2e/` (3 specs, met simulator en broker).
- **macOS:** `say -v Xander` (nl_NL) is beschikbaar; ffmpeg en sox niet.
- Gerelateerde todo's en open vragen:
  - `.todos/backend/tests/migratietests-zonder-omgevingsvariabele.md` (in het fundament, deze sprint maakt een migratie)
  - `.docs/open-vragen/meters-op-controlescherm.md` (aanname optie 1, zie Besluiten)
  - `.docs/open-vragen/knop-op-controller.md` (de duimknop doet in deze sprint niets)
  - `.todos/frontend/e2e/eigen-broker-voor-e2e.md` (relevant voor de e2e in fase 3)

## Gewenste situatie

- **Flow:** stroom D stap 1–5. Stap 6 (naar buiten, stroom C) toont alleen de stand "Neem je communicator mee naar
  buiten"; er gebeurt nog niets met het log (sprint 6).
- **Regels:**
  - Een code is precies 4 cijfers en uniek over apparaten. Rem: 10 foute pogingen per minuut **per communicator**.
  - Bij de eerste geslaagde inlog wordt de communicator gekoppeld (zie Besluiten, "Koppelen"). Een tweede inlog
    met dezelfde code geeft alleen een nieuw cookie.
  - Een speler mag alleen de spelerendpoints; de rest geeft 403.
  - De kop volgt `devices.mode`; de communicator spreekt bij een wisseling (niet bij dezelfde waarde opnieuw).
- **Datamodel:** uit `04-datamodel.md`: `devices.login_code`, `player_id`, `mode`; `players` (met `comm_energy`,
  `buddy_element`, `onboarded_at`), `guardians`, `meters`, `messages`, `quests`. **Niet** in deze sprint:
  `log_sessions`, `log_chunks`, `outings`, `outing_results` (sprint 6), `chapters` (sprint 8).
- **UI:** #10 Communicator verbinden, #2 Controlescherm (standen "eerste opdracht", "op pad", en de lege stand
  "nog niet gekoppeld" voor de beheerder), #11 Kaart, #9 blok Koppeling, #8 Instellingen, en `/start` voor wie zonder
  cookie op een spelerscherm komt.

## Buiten scope

- Log, buiten-periodes, energie verdienen, vervolgopdrachten, het eerste contact en het commando `signal` → sprint 6.
- Stand "Wachten op de communicator…" op #2: alleen als component met fixture; de echte trigger komt in sprint 6.
- Echte sensorwaarden voor temperatuur en kompas (meters staan op `needs_repair`) → later.
- Een betere TTS-dienst voor productie → todo `.todos/tools/betere-tts-voor-productie.md`.
- Hoofdstukken met Claude, #3, #4 → sprint 8. `AdventureView.vue` verdwijnt.

## Werkafspraken (gelden voor elke fase)

- Lees eerst `CLAUDE.md` en `.claude/rules/*.md`. **Alle code in het Engels** (identifiers, enums, comments,
  commits); alleen teksten voor de gebruiker in het Nederlands. Geen `any`, geen suppressies zonder toelichting.
- Problemen buiten de scope gaan als todo in `.todos/` (skill `todo-beheer`). Onduidelijkheden die een besluit
  vragen gaan in `.docs/open-vragen/` (skill `open-vragen`).
- **Git:** de sprint draait op `sprint/5-onboarding`, vanaf `main`. Parallelle tracks werken in een eigen
  worktree op `sprint-5/fase-<n>-<track>` en committen alleen daar. Alleen de leider merget. Pushen alleen
  na akkoord van de gebruiker, aan het eind van de sprint. Engelse conventional commits met de Co-Authored-By-regel.
  Noem bestanden bij naam bij `git add`/`git commit`; nooit `git add -A`, `git add .` of een kale `git commit`.
- **Bestandseigendom:** een parallelle track wijzigt alleen de bestanden in zijn eigendomslijst. Gedeelde bestanden
  worden alleen in fundament of integratie gewijzigd:
  - modellen, migraties, `backend/app/models/__init__.py`, `backend/app/api/v1/router.py`, `backend/app/api/deps.py`,
    `backend/app/core/security.py`, `backend/app/schemas/*.py`, `backend/tests/factories.py`, `backend/tests/conftest.py`;
  - `contract/messages.json`, `backend/app/iot/contract.py`, `backend/app/iot/dynsec.py`, `backend/tests/test_contract.py`,
    `firmware/lib/contract/**`, `firmware/test/test_contract/**`, `firmware/platformio.ini`;
  - `frontend/src/router/routes.ts`, `frontend/src/router/guard.ts`, `frontend/src/App.vue`, `frontend/src/stores/auth.ts`,
    `frontend/src/types/schema.d.ts`, `frontend/src/test/**`, `frontend/src/components/ui/**`, `frontend/package.json`;
  - `docs/README.md`, `frontend/src/content/help/categories.json`.
- Elke modelwijziging krijgt een Alembic-migratie; test hem op een testdatabase (zie "Lokaal testen").
- Na schema- of routewijzigingen: types genereren (`npx openapi-typescript http://localhost:<poort>/openapi.json --output src/types/schema.d.ts`).
- Controles: backend `.venv/bin/pytest` en `.venv/bin/ruff check .`; frontend `npm run lint`, `npm run build`
  en `npm run test`. Voeg geen nieuwe meldingen toe.
- **Firmware** volgt de skills `esp32-development` en `device-koppeling`:
  - na elke firmwarewijziging `pio run -e dev`, `pio run -e prod`, `pio run -e ota` en `pio test -e native` (vanuit
    `firmware/`; `pio` staat in `~/.platformio/penv/bin/`);
  - de flash blijft onder 85 % van een app-partitie; na het verbinden blijft minstens 50 KB interne heap vrij;
  - modules blokkeren nooit: `begin()` plus `maintain()` op `millis()`; WAV afspelen gebeurt in stukjes.
- **OTA naar het dev-bord:** agents mogen firmware (`appcreator flash --env ota`) **en het bestandssysteem**
  (`pio run -e ota -t uploadfs`) via OTA naar het dev-bord sturen en daarna zelf de logs controleren (regels in de
  skill `esp32-development`). Nooit via USB flashen. De eindtest op het apparaat doet de gebruiker (stop 1 en 2).
- **Simulator eerst:** elk nieuw commando of topic werkt in `tools/simulate_device.py` voordat het bord het krijgt.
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
- Documentatie (skill `documentatie`, "Tijdens een fase"): nieuwe route → `meta.help` en een conceptartikel in
  `frontend/src/content/help/`; nieuwe configuratievariabele → `docs/configuratie.md`; nieuw CLI-commando of
  beheertaak → `docs/beheer.md`. Docs: hooguit 400 woorden, elk doc in de index, `npx prettier --check src/content/help`.
- Na elke fase schrijft de leider "Stand na fase N" in dit document en een faseverslag in deze map.
- **Poorten:** Postgres **5434**, backend **8200**, frontend **5300**; testbackends van agents **8201–8209**
  (track A 8201, B 8202, C 8203, D 8204, E 8205); end-to-end **8210/5310**; MQTT **1885**.

### Lokaal testen zonder de database van de gebruiker te raken

1. Testdatabase: `docker exec questgame-postgres createdb -U postgres questgame_<naam>_test`
   (de naam moet "test" bevatten).
2. Testbackend: `DATABASE_URL=postgresql+asyncpg://postgres:postgrespassword@localhost:5434/questgame_<naam>_test .venv/bin/uvicorn app.main:app --port <8201+>`.
3. Ruim daarna op: testbackend stoppen, `docker exec questgame-postgres dropdb -U postgres questgame_<naam>_test`.

### Commando's die de gebruiker typt (stop 1 en 2)

| Commando | Wat het doet | Let op |
| :--- | :--- | :--- |
| `appcreator flash --env ota` | Firmware via wifi naar het bord | Leest `OTA_PASSWORD` en `OTA_HOST` uit de `.env` in de projectroot (via `firmware/scripts/ota_env.py`); macOS vraagt "Lokaal netwerk" voor de terminal |
| `cd firmware && pio run -e ota -t uploadfs` | De WAV-bestanden (map `firmware/data/`) via wifi naar LittleFS | Zelfde `.env` en toestemming; wist alleen de LittleFS-partitie |
| `backend/.venv/bin/python tools/provision_device.py --name "<naam>" --code 3751` | Een nieuw apparaat instellen via USB, met code | `--code` is nieuw (track A); voor het bestaande bord: de code kiezen op #9 |
| `appcreator dev` | Alles starten met gecombineerde logs | De firmwarelogs komen via het topic `log` in de backendlogs |

## Besluiten (afgestemd met de gebruiker)

- **Ontwerp:** herzien op 2026-11-07 (`/brainstorm-architect`): twee ingangen, continu loggen, controlescherm,
  `mode` retained, stem als WAV. Zie de bestanden in `.docs/ontwerp/`.
- **Stem maken:** `tools/make_phrases.py` met een verwisselbare engine (`--engine say`, standaard; macOS `say -v Xander`,
  offline). Het robot-effect in puur Python (module `wave`, bijv. ringmodulatie), uitvoer mono 16 kHz 16 bit naar
  `firmware/data/phrases/<sleutel>.wav`, in git. De teksten staan één keer in het contract (`phrases`). Een betere
  TTS-dienst voor productie wordt later een tweede engine (todo), zonder wijziging in firmware of backend.
- **Wie spreekt wanneer:** de **communicator** speelt de zin bij een wisseling van `mode` zelf af (ook zonder wifi):
  `unlinked` → `not_connected_log_in` (ook bij elke opstart in `unlinked`), `low_energy` → `connected_low_energy`.
  Dezelfde waarde opnieuw (bijv. na herverbinden) geeft geen stem. Het commando `play_phrase` bestaat voor beheer,
  tests en later; de backend stuurt het bij het koppelen **niet** (dat zou dubbel spreken). *(Herziet `05-api-en-toegang.md`
  op dit punt; de integratie past dat aan.)*
- **Lokaal (wachtwoord uit):** zonder cookie ben je beheerder, zoals nu. Met de code word je speler; uitloggen maakt je
  weer beheerder. Zo zijn beide rollen lokaal en in de e2e te testen.
- **OTA van het bestandssysteem:** agents mogen `uploadfs` via OTA naar het dev-bord doen, met dezelfde regels.
- **Schermen:** de mockups in `mockups/` zijn de bron. Ze worden omgezet naar Vue met de design tokens; avatars,
  communicator en meters als SVG-componenten. De `.dc.html`-bestanden zijn naslag (ze renderen niet los zonder de
  canvas-runtime); de agent vergelijkt zijn eigen screenshot met de mockup-afbeeldingen van het canvas.
- **Cookie:** `<verloopmoment>.<rol>.<player_id>.<hmac>` met rol `admin` of `player` (`player_id` 0 bij admin); de hmac
  ondertekent alle drie. Een oud cookie `<verloopmoment>.<hmac>` geldt als `admin` tot het verloopt. Sleutel blijft
  `sha256("questgame-session:" + APP_PASSWORD)` (bij een leeg wachtwoord lokaal ook geldig).
- **Speler:** er is één speler. De backend maakt hem aan bij het opstarten als hij ontbreekt (naam "Speler", net als
  het speelveld). `GET /player` geeft hem altijd.
- **Koppelen** (eerste geslaagde inlog, één transactie): `devices.player_id`; `players.onboarded_at` = nu en
  `buddy_element` uit het meteorologische jaargetijde van vandaag (mrt–mei `water`, jun–aug `fire`, sep–nov `wind`,
  dec–feb `ice`); `comm_energy` = 5; vier `guardians` (`offline`, zonder `revealed_at`); negen `meters` volgens de
  aanname hieronder; de eerste opdracht (`source` `onboarding`, `run_intervals`, `{"runs": 3, "seconds": 20}`,
  `energy_reward` 30, instructie "Ren 3 keer kort, telkens 20 tellen. Neem alleen je communicator mee."); het bericht
  van de communicator zelf ("Communicatie-energie laag! Laad op door buiten te rennen.", `template_key`
  `onboarding_energy_low`, `clarity` 100); daarna `devices.mode` = `low_energy` en publiceren (retained).
- **Meters bij de start** (aanname, optie 1 uit `.docs/open-vragen/meters-op-controlescherm.md`): `battery`,
  `movement` en `connection` `working`; de rest `needs_repair`. Waarden: `battery` = laatste `battery_pct`;
  `movement` = "werkt" als er in de laatste 5 minuten telemetrie was; `connection` = `weak` zolang `comm_energy` < 50,
  `none` als de communicator offline is.
- **Rang:** "Nieuwe wachter", een vaste tekst in de backend (`GET /console` geeft hem mee).
- **Live op #2:** de WebSocket `/console/stream` stuurt alleen een seintje `{"type": "console"}`; de frontend haalt dan
  `GET /console` opnieuw op. Eén bron van waarheid, geen losse deelupdates. Ook bij online/offline van de gekoppelde
  communicator.
- **Reset onboarding:** `POST /player/reset-onboarding` wist wachters, meters, berichten en opdrachten van de speler,
  zet `comm_energy` 5, `onboarded_at` leeg, ontkoppelt de communicator(s) en zet hun `mode` op `unlinked` (retained);
  de code blijft staan.
- **Duimknop:** doet niets in deze sprint (`.docs/open-vragen/knop-op-controller.md`).
- **Foutteksten (herzien in fase 1):** `useApiError`/`useFormFeedback` tonen nooit de backend-`detail`. Elke rij
  "backend: …" in de foutcodetabel geeft het scherm zelf door via `messages` per status, met dezelfde Nederlandse
  tekst (de backend houdt de tekst als constante). Geldt voor player-login 404/429, 403, messages-read 404,
  login-code 404/409 en unlink 404. Track C en D doen dit in hun schermen.
- **WebSocket 4403 (fase 1):** een speler op `/devices/stream` krijgt sluitcode 4403 (aanvulling op de foutcodetabel).

## Fase 1 – Fundament (sequentieel)

**Doel**: het contract, het datamodel, de rollen en de stubs vastleggen, zodat vijf tracks tegelijk kunnen bouwen,
en op het bord bevestigen dat `mode` aankomt.

- **Contract** (skill `device-koppeling`):
  - topic `mode`: `backend_to_device`, QoS 1, `retain: true`, payload `{"v": 1, "mode": "unlinked" | "low_energy" | "connected"}`;
    lijst `modes` in het contract;
  - commando `play_phrase` met `phrase` (een sleutel uit `phrases`); foutcode `not_found`;
  - lijst `phrases`: `not_connected_log_in` = "Niet verbonden. Log in.", `connected_low_energy` = "Verbonden. Energie laag.";
  - code opnieuw genereren voor backend en firmware; `test_contract.py` en de native contracttests bij.
- **Broker-rechten** (`backend/app/iot/dynsec.py`): het apparaat mag `subscribeLiteral` op zijn eigen `mode`, de backend
  mag publiceren op `+/mode`; bestaande apparaten worden bij het opstarten bijgewerkt (zoals in sprint 4).
- **`publish_mode(device)`** in `backend/app/iot/service.py` (eigenaar: fundament; tracks roepen hem aan): publiceert
  `devices.mode` retained. Bij het opstarten publiceert de backend `mode` voor alle apparaten opnieuw.
- **Datamodel:** modellen `Player`, `Guardian`, `Meter`, `Message`, `Quest` (nieuwe bestanden in `backend/app/models/`)
  en de velden op `Device`; migratie `0006_onboarding`; `ensure_player()` bij het opstarten (naast het speelveld);
  enums (`GuardianElement`, `GuardianStatus`, `MeterKey`, `MeterState`, `MessageKind`, `QuestSource`, `QuestStatus`,
  `DeviceMode`) in de modellen; de questcatalogus in `backend/app/services/quest_catalog.py` (`run_intervals`,
  `stand_still`, `be_outside`, met grenzen uit `04-datamodel.md`).
- **Todo migratietests:** `test_migrations.py` leest `TEST_DATABASE_URL` ook uit `backend/.env`
  (`.todos/backend/tests/migratietests-zonder-omgevingsvariabele.md`), zodat 0006 echt getest wordt.
- **Rollen:** `security.py` maakt en controleert het nieuwe cookie (`make_session_token(password, role, player_id)`,
  `read_session(token) -> Session | None` met `role` en `player_id`); `deps.py` krijgt `current_session`,
  `require_auth` (ingelogd), `require_admin` en `require_player_or_admin` (geeft de `player_id`; bij admin de ene
  speler). Alle bestaande routers krijgen `require_admin`; de nieuwe spelerrouters `require_player_or_admin`.
  Lokaal zonder wachtwoord: geen cookie = admin. WebSocket-varianten met sluitcode 4401.
- **Schemas** (`backend/app/schemas/`): `PlayerLoginRequest`, `PlayerRead`, `PlayerUpdate`, `ConsoleRead` (met
  `GuardianRead`, `MeterRead`, `QuestRead`, `MessageRead`, `ConsoleDevice`), `PlayerMapRead`, `LoginCodeUpdate`,
  `AuthStatus` met `role`.
- **Endpoint-stubs** (501), met `responses=` volgens de foutcodetabel: `POST /auth/player-login` (in `auth.py`),
  `GET`/`PUT /player`, `POST /player/reset-onboarding` (`player.py`), `GET /console`, `POST /messages/{id}/read`,
  WS `/console/stream` (`console.py`), `GET /player-map` (`player_map.py`), `PUT /devices/{id}/login-code`,
  `POST /devices/{id}/unlink` (in `devices.py`). `GET /play-area/map.svg` ook voor de speler.
- **Foutcodetabel** (enige bron, ook voor tests en e2e):

| Endpoint | Fout | Status | Wat de gebruiker ziet |
| :--- | :--- | :--- | :--- |
| `POST /auth/player-login` | `device_id` onbekend | 404 | backend: "Deze communicator kennen we niet. Vraag het aan wie je communicator bewaart." |
| | code fout, of het apparaat heeft nog geen code | 401 | frontend: vakjes schudden, geen tekst |
| | code niet 4 cijfers | 422 | (kan niet via het cijferblok) |
| | te veel pogingen voor deze communicator | 429 | backend: "Wacht even en probeer het opnieuw" |
| elk beheer-endpoint | met een spelercookie | 403 | backend: "Dit mag alleen de beheerder" |
| elk endpoint behalve `/health`, `/auth/*` | geen geldig cookie (wachtwoord aan) | 401 | frontend: naar `/start` (spelerroute) of `/inloggen` (beheer) |
| `GET /console` | nog geen communicator gekoppeld | 409 | frontend: "Nog geen communicator gekoppeld" (beheerder) |
| `POST /messages/{id}/read` | bericht bestaat niet of is van een ander | 404 | "Bericht niet gevonden" (constante in backend en frontend) |
| `GET /player-map` | nog geen veelhoek getekend | 409 | frontend: "De kaart is nog niet klaar." |
| `PUT /devices/{id}/login-code` | apparaat onbekend | 404 | frontend: "Dit apparaat bestaat niet (meer). Vernieuw de pagina." (backend-`detail` noemt de id) |
| | code al in gebruik bij een ander apparaat | 409 | backend: "Deze code is al in gebruik" |
| | niet precies 4 cijfers | 422 | frontend: "Precies 4 cijfers" |
| `POST /devices/{id}/unlink` | apparaat onbekend | 404 | frontend: "Dit apparaat bestaat niet (meer). Vernieuw de pagina."; niet gekoppeld → gewoon 204 |
| `PUT /player` | naam leeg of > 50, leeftijd buiten 6–14 | 422 | frontend-velden |
| WS `/console/stream` | geen geldig cookie | sluitcode 4401 | frontend: naar `/start` |
| WS `/devices/stream` | met een spelercookie | sluitcode 4403 | (aanvulling fase 1) |

- **Contracttests:** `backend/tests/test_contract_player_login.py`, `test_contract_player.py`, `test_contract_console.py`,
  `test_contract_player_map.py`, `test_contract_device_link.py` (verwachten 501; eigenaar zie de tracks) en
  `test_roles.py` (fundament: speler krijgt 403 op beheer, oud cookie = admin, lokaal zonder cookie = admin).
- **Gedeelde helpers:**
  - `notify_console(player_id)` in `backend/app/services/console_events.py` (stub in het fundament, eigenaar track B):
    stuurt `{"type": "console"}` naar de open `/console/stream`-verbindingen van die speler. Track A roept hem aan na
    koppelen en reset.
  - `build_console_read(db, player_id)` in `backend/app/services/console.py` (eigenaar track B).
  - `link_device(db, device, player)` en `reset_onboarding(db, player)` in `backend/app/services/onboarding.py`
    (eigenaar track A).
- **PATCH-semantiek:** `PUT /player` vervangt naam en leeftijd (leeftijd mag `null`); `PUT /devices/{id}/login-code`
  met `{"login_code": "3751"}`, `null` wist de code.
- **Gedeelde weergaveregels:** energie als geheel getal 0–100; de meter op #2 toont `ceil(energy / 10)` van 10 blokjes;
  berichten nieuwste boven; ▒-plekken uit `clarity` deterministisch op het bericht-id (functie in de frontend,
  track C; in deze sprint is `clarity` altijd 100).
- **Frontend:**
  - `stores/auth.ts` met `role` en `playerLogin(deviceId, code)`; `/auth/me` geeft `role`.
  - `guard.ts`: speler mag alleen `meta.player`-routes (#10, #2, #11, `/start`, help niet); anders naar `/`. Zonder
    cookie (wachtwoord aan): spelerroutes → `/start`, beheerroutes → `/inloggen`.
  - `routes.ts`: `/c/:deviceId` (`player-connect`, publiek), `/` (`console`), `/kaart` (`player-map`), `/start`
    (`player-start`, publiek), `/instellingen` (`settings`, beheer); lege views. `AdventureView.vue` en zijn test weg.
  - `App.vue`: geen app-bovenbalk voor de speler en op `meta.layout === 'player'`-routes zonder admin; de beheerder
    ziet de bestaande balk boven #2. Menu Beheer: Instellingen erbij; "Avontuur" heet "Controlescherm".
  - Fixtures per schermstand in `frontend/src/test/fixtures/console.ts`: `consoleFirstQuest` (net gekoppeld),
    `consoleOnTheWay` (melding gesloten), `consoleWaiting` (wachten, voor later), `consoleNotLinked` (409),
    `playerMapReady`, `playerMapNotReady`; plus `deviceLinked`/`deviceWithoutCode` voor #9.
  - Types genereren.
- **Help en docs:** stubartikelen (met frontmatter) voor `speler/verbinden`, `speler/controlescherm`, `speler/kaart`,
  `beheer/instellingen`, `apparaten/koppeling`; categorie `speler` in `categories.json`; indexregels in `docs/README.md`
  voor `docs/onderdelen/onboarding.md` en `docs/onderdelen/stem.md` (stubs).
- **Firmware (minimaal):** `board_build.filesystem = littlefs` in `platformio.ini`; `mqtt_link` abonneert ook op het eigen
  `mode`-topic en geeft de waarde door aan een callback; `main.cpp` logt `mode=<waarde>` via `remote_log`. Simulator:
  abonneert op `mode` en logt de waarde.
- **Navigatie per scherm** (fundament): menu-items en routes zoals hierboven; de link "Kaart" op #2 en "Terug" op #11
  bouwt track C in de eigen views.
- **Stop 1 – rooktest op het bord** (na de controles): een agent stuurt de firmware via OTA naar het dev-bord; de leider
  zet via de testbackend `mode` op `low_energy` en terug; de agent ziet `mode=low_energy` in de logs, ook na een herstart
  van het bord (retained). Daarna kort bevestigen door de gebruiker.
- Te beslissen: geen.

## Fase 2 – Tracks (parallel)

**Doel**: de vier plakken bouwen, elk in een eigen worktree.

### Track A – Koppeling en beheer (backend, plak 23)

- Eigendom: `backend/app/api/v1/endpoints/auth.py`, `backend/app/api/v1/endpoints/player.py`,
  `backend/app/api/v1/endpoints/devices.py`, `backend/app/services/onboarding.py`, `backend/app/services/player.py`,
  `tools/provision_device.py`, `backend/tests/test_contract_player_login.py`, `backend/tests/test_contract_player.py`,
  `backend/tests/test_contract_device_link.py`, `backend/tests/test_onboarding.py`, `backend/tests/test_player.py`,
  `backend/tests/test_provision_device.py`, `docs/beheer.md`
- `POST /auth/player-login` met een rem per `device_id` (zelfde klasse als `login_throttle`, per sleutel),
  `hmac.compare_digest`; koppelen via `link_device` (zie Besluiten), daarna `publish_mode` en `notify_console`.
- `GET`/`PUT /player`, `POST /player/reset-onboarding` (zie Besluiten), `PUT /devices/{id}/login-code`,
  `POST /devices/{id}/unlink` (ontkoppelen, `mode` `unlinked`, publiceren). `GET /devices/{id}` geeft `login_code`,
  `player_id` en `mode` mee (schema uit het fundament).
- `provision_device.py --code <4 cijfers>`: zet de code via de API na het aanmaken; zonder `--code` een melding "Kies
  een code op #9 Apparaten". `docs/beheer.md` bij.
- Tests: koppelen maakt alles precies één keer, tweede inlog koppelt niet opnieuw, rem per apparaat, reset, 409 bij
  dubbele code, `mode` wordt gepubliceerd (mock op de broker).

### Track B – Controlescherm en kaart (backend, plak 24 en 26)

- Eigendom: `backend/app/api/v1/endpoints/console.py`, `backend/app/api/v1/endpoints/player_map.py`,
  `backend/app/services/console.py`, `backend/app/services/console_events.py`, `backend/app/services/player_map.py`,
  `backend/tests/test_contract_console.py`, `backend/tests/test_contract_player_map.py`, `backend/tests/test_console.py`,
  `backend/tests/test_player_map.py`
- `build_console_read`: speler, rang, energie, wachters (naam alleen bij `revealed_at`; namen en kleuren in de code),
  meters met waarden (zie Besluiten), de open opdracht, de laatste 20 berichten, de communicator (online, laatste
  contact). 409 zonder koppeling.
- `POST /messages/{id}/read`; WS `/console/stream` met `notify_console`, ook bij online/offline en nieuwe telemetrie
  van de gekoppelde communicator (aanhaken op de bestaande hub, zonder `backend/app/iot/` te wijzigen; lukt dat niet,
  meld het).
- `GET /player-map`: plekken (naam, soort, afstand, richting; uit de bestaande speelveld-services), basislabel
  "Jouw basis", `overzij_color` = `comm_energy`. 409 zonder veelhoek. Geen coördinaten of adres in het antwoord.

### Track C – Spelerschermen (frontend, plak 23, 24, 26)

- Eigendom: `frontend/src/views/player/*`, `frontend/src/components/player/*`, `frontend/src/stores/console.ts`,
  `frontend/src/composables/useConsoleStream.ts`, `frontend/src/content/help/speler/*`,
  `frontend/e2e/player-screens.spec.ts`
- #10 (`mockups/Main.dc.html`), #2 (`mockups/Controle-start.dc.html`, `Controle-bericht.dc.html`), #11
  (`mockups/Kaart.dc.html`) en `/start`, volgens `06-schermen.md` en de foutcodetabel. SVG-componenten:
  `CommunicatorFigure` (kop in de kleur van `mode`), `GuardianAvatar` (offline grijs / online in elementkleur),
  `MeterDial`, `EnergyGauge`. Alleen het donkere thema; 1180 × 820 is het doelformaat, tot 1024 breed bruikbaar.
- Standen van #2 tegen de fixtures: eerste opdracht (melding met "Ik ga rennen!"), op pad, wachten, niet gekoppeld.
  De melding "Ik ga rennen!" onthoudt per opdracht dat hij gesloten is (`localStorage`, met try/catch).
- `data-socket-status` op #2. Screenshot-check van elk scherm tegen de fixtures (Playwright, alleen voor de agent; geen
  pixeltest in de suite).

### Track D – Beheerschermen (frontend, plak 23)

- Eigendom: `frontend/src/views/SettingsView.vue`, `frontend/src/components/devices/DeviceLinkCard.vue`,
  `frontend/src/views/devices/DeviceDetailView.vue`, `frontend/src/stores/player.ts`,
  `frontend/src/content/help/beheer/*`, `frontend/src/content/help/apparaten/koppeling.md`
- #9 tab Overzicht: blok Koppeling (code tonen en wijzigen, gekoppelde speler, `mode` als "Rood: niet verbonden" /
  "Grijs: energie laag", "Ontkoppelen" met bevestiging). Zonder code: "Kies een code; zet hem onder de schroefdop".
- #8 Instellingen: naam en leeftijd; energie, maatje en "onboarding gedaan op" (alleen lezen); "Onboarding opnieuw
  starten" met een bevestigingsdialoog.

### Track E – Kop en stem (firmware en tools, plak 23 en 25)

- Eigendom: `firmware/src/head.cpp`, `firmware/src/head.h`, `firmware/src/voice.cpp`, `firmware/src/voice.h`,
  `firmware/src/audio.cpp`, `firmware/src/audio.h`, `firmware/src/led_ring.cpp`, `firmware/src/led_ring.h`,
  `firmware/src/main.cpp`, `firmware/src/commands.cpp`, `firmware/src/config_store.cpp`, `firmware/src/config_store.h`,
  `firmware/lib/wav/*`, `firmware/test/test_wav/*`, `firmware/test/test_head/*`, `firmware/data/phrases/*`,
  `tools/make_phrases.py`, `tools/simulate_device.py`, `tools/README.md`, `backend/tests/test_simulator.py`,
  `backend/tests/test_make_phrases.py`, `docs/onderdelen/firmware.md`, `docs/onderdelen/stem.md`
- `head`: de kop volgt `mode` (`unlinked` rood knipperend ± 1,1 s; `low_energy` rustig grijs met een zwak gouden
  randje; `connected` voorlopig zacht wit), bewaard in NVS; zonder bewaarde waarde `unlinked`. Tests (`led_ring`)
  winnen tijdelijk. Helderheid binnen de grenzen van `led_ring`.
- `voice`: `play_phrase` en de zinnen bij een wisseling (zie Besluiten); WAV-header controleren (`lib/wav`, native
  getest), afspelen in stukjes via I2S zonder te blokkeren; ontbrekend bestand → korte piep, logregel en `not_found`.
- `tools/make_phrases.py`: leest `phrases` uit het contract, engine `say` (`say -v Xander -o … --data-format=LEI16@16000`),
  robot-effect in puur Python, schrijft `firmware/data/phrases/<sleutel>.wav`; `--engine` is uitbreidbaar (interface
  met één functie `synthesize(text) -> wav bytes`); test met een nep-engine. De WAV's in git.
- Simulator: houdt `mode` bij, logt "🔊 <tekst>" bij een wisseling en bij `play_phrase`.
- OTA naar het dev-bord (firmware en `uploadfs`), zelf de logs controleren; hardware-checklist voor stop 2 in het rapport.

## Fase 3 – Integratie (sequentieel)

**Doel**: tracks samenvoegen, routes en navigatie koppelen, types genereren en stroom D end-to-end testen.

- Mergen in stappen: A + B (backend, `notify_console`), dan C + D (frontend), dan E (firmware); controles na elke stap.
- Types opnieuw genereren; fixtures vergelijken met echte antwoorden van de backend.
- `05-api-en-toegang.md` bijwerken voor "Wie spreekt wanneer" en eventuele afwijkingen.
- **E2E** (`frontend/e2e/onboarding.spec.ts`, met de simulator en de broker): simulator starten (log "Niet verbonden.
  Log in.") → code zetten als beheerder → als speler `/c/<id>` openen → foute code (faalt volgens de foutcodetabel,
  vakjes leeg) → goede code → #2 met 5%, vier offline wachters en de melding → "Ik ga rennen!" → stand "op pad" →
  simulator logt `mode=low_energy` en "🔊 Verbonden. Energie laag." → #11 toont de plekken → beheerder: "Onboarding
  opnieuw starten" → simulator weer `unlinked` en de stem.
- **Stop 2 – checklist voor de gebruiker op de FireBeetle:** firmware en bestandssysteem via OTA; bord aanzetten → rood
  knipperen en "Niet verbonden. Log in."; code kiezen op #9; QR-link op de tablet openen (`/c/<id>`) → code → kop grijs
  met "Verbonden. Energie laag."; herstarten → grijs, geen stem; "Onboarding opnieuw starten" → rood en de stem.
- Documentatie (skill `documentatie`, "Bijwerken na een sprint") en het sprintverslag.

## Stand na fase 1 (Fundament) – klaar

Commits `335292e`…`a95e8e2` op `sprint/5-onboarding`. Laatste volledige `pytest` (657) en `npm run test` (461) op `41ce504`.

### Besluiten
- Foutteksten en 4403: zie "Besluiten" (herzien in fase 1).
- `publish_mode(broker, device) -> bool` krijgt de broker mee (tracks geven `iot.broker`/`get_iot().broker` door).
- `players.buddy_element` is nullable tot de eerste koppeling; `quests.chapter_id` ontbreekt tot sprint 8.
- `player-login`, `reset-onboarding` en `messages/{id}/read` geven 204 zonder body.

### Datamodel
- Migratie `0006_onboarding`: `players`, `guardians`, `meters`, `messages` (tabel van de speler), `quests`;
  `devices.login_code` (uniek), `devices.player_id`, `devices.mode`.
- Enums: `DeviceMode`, `GuardianElement`, `GuardianStatus`, `MeterKey`, `MeterState`, `MessageKind`, `QuestSource`,
  `QuestStatus`, `QuestType`. Questcatalogus: `backend/app/services/quest_catalog.py`.
- `ensure_player`/`get_player` in `backend/app/services/player_setup.py` (bij het opstarten).

### Backend
- `backend/app/iot/service.py`: `publish_mode`, `publish_all_modes` (na elke brokerverbinding), `sync_backend_role`.
  `dynsec`: apparaat leest eigen `mode`, backend publiceert op `+/mode`.
- `backend/app/core/security.py`: `make_session_token(password, role, player_id)`, `read_session`, `Session`, `Role`,
  `KeyedThrottle` en `player_login_throttle` (rem per communicator, voor track A).
- `backend/app/api/deps.py`: `current_session`, `require_auth`, `require_admin`, `require_player_or_admin` (alias
  `PlayerId`), `websocket_admin`, `websocket_player_id`, `not_built()`.
- Stubs voor de tracks: `services/onboarding.py` (`link_device(db, device, player) -> None`,
  `reset_onboarding(db, player) -> list[Device]`), `services/console.py` (`build_console_read(db, player_id) ->
  ConsoleRead`, `NoLinkedDeviceError`), `services/console_events.py` (`notify_console(player_id)`, no-op).
- Schemas: `schemas/player.py`, `schemas/console.py` (berichtschema heet `PlayerMessageRead`; `MeterRead.value` is
  getal of tekst), `schemas/player_map.py`, `schemas/auth.py` (`role`), `schemas/device.py` (`login_code`, `player_id`, `mode`).
- Tests: `test_roles.py`, `test_device_mode.py`, `test_player_setup.py`, de vijf `test_contract_*` (501 plus 401/403/422).
  `conftest.py`: fake broker registreert publishes, fixture `player_client`, helper `player_cookie()`.
  `factories.py`: `make_player`, `make_device`, `make_linked_player`.

### API
- Stubs (501): `POST /auth/player-login`, `GET`/`PUT /player`, `POST /player/reset-onboarding`, `GET /console`,
  `POST /messages/{id}/read`, WS `/console/stream` (4401 werkt al), `GET /player-map`, `PUT /devices/{id}/login-code`,
  `POST /devices/{id}/unlink`. Alle bestaande routers `require_admin`; `GET /play-area/map.svg` ook voor de speler.

### Frontend
- `stores/auth.ts` (`role`, `playerLogin`), `router/guard.ts`, `router/routes.ts` (`/`, `/c/:deviceId`, `/start`,
  `/kaart`, `/instellingen`); lege views `views/player/{ConnectView,ConsoleView,PlayerMapView,StartView}.vue` en
  `views/SettingsView.vue`. `AdventureView` weg. `App.vue`: geen balk voor de speler; menu "Controlescherm", "Instellingen".
- `api.ts` stuurt bij een 401 van player-login niet door (foute code).
- Fixtures `frontend/src/test/fixtures/console.ts`: `consoleFirstQuest`, `consoleOnTheWay`, `consoleWaiting`,
  `consoleNotLinked`, `playerMapReady`, `playerMapNotReady`, `deviceLinked`, `deviceWithoutCode`, `playerNew`,
  `playerOnboarded`, `metersAtStart`. Types gegenereerd.
- Geen nieuwe shadcn-componenten nodig (dialog, alert-dialog, form, input, card, badge, sheet bestaan).
- Help: stubs `speler/{verbinden,controlescherm,kaart}`, `beheer/instellingen`, `apparaten/koppeling`; categorieën
  `speler` en `beheer`. Docs: stubs `docs/onderdelen/onboarding.md`, `docs/onderdelen/stem.md` in de index.

### Firmware en tools
- Contract: topic `mode`, `modes`, `phrases`, `play_phrase`, `not_found` (backend `contract.py`, firmware `contract.h`/
  `messages.*` met `parseMode`, `isMode`, `isPhrase`).
- Firmware 0.4.2: `board_build.filesystem = littlefs`; `mqtt_link` geeft `mode` aan een callback; `main.cpp` logt
  `mode=<waarde>`. `commands.cpp`: `play_phrase` antwoordt voorlopig `not_found` (track E vervangt dit).
- Simulator: logt `mode`; `play_phrase` voorlopig `not_found`.
- Rooktest (stop 1): OTA naar `firebeetle`; `mode=low_energy` kwam binnen, ook na herstart (retained); teruggezet op `unlinked`.

### Todo's
- Opgelost: `.todos/backend/tests/migratietests-zonder-omgevingsvariabele.md`.
- Nieuw: `.todos/backend/app/api/v1/endpoints/retained-mode-wissen-bij-verwijderen.md`.

### Nog open
- De hoofd-`backend/.env` heeft geen `TEST_DATABASE_URL`: de pre-commit-hook slaat daar de Postgres-migratietests over.

## Stand na fase 2 (Tracks) – klaar

Vijf tracks parallel, gemerged in `ad59552` (A), `7ca5c1b` (B), D, C en `c0c452c` (E). Na alle merges: pytest 745 groen
(4 skipped), ruff schoon, lint/build OK, `npm run test` 555 groen, `pio run -e dev/prod/ota` OK, `pio test -e native` 46 groen.

### Backend
- **A:** `services/onboarding.py` (`link_device(db, device, player, now=None)` met rij-lock, `reset_onboarding`,
  `unlink_device -> bool`, `season_element`, `mode_for_energy`); `services/player.py` (`player_login` met
  `UnknownCommunicator`/`TooManyCodes`/`WrongCode`, `load_player`, `replace_name_and_age`). Endpoints `POST /auth/player-login`
  (204 + spelercookie), `GET`/`PUT /player`, `POST /player/reset-onboarding`, `PUT /devices/{id}/login-code`,
  `POST /devices/{id}/unlink` (publiceert `mode` alleen bij wisseling; `notify_console` voor de oude speler).
  `tools/provision_device.py --code` (controleert vooraf of de code vrij is). Een spelercookie van een verdwenen speler → 401.
- **B:** `services/console.py` (`build_console_read`, `RANK`, `GUARDIAN_NAMES` Firo/Wian/Ysa/Nera, `GUARDIAN_COLORS`,
  `mark_message_read`, `MessageNotFoundError`); `services/console_events.py` (wachtrij per speler, `notify_console`);
  `services/player_map.py` (`build_player_map`, `NoBoundaryError`). WS `/console/stream` stuurt direct na openen een
  eerste `{"type":"console"}` en abonneert zelf op `iot.hub` voor `status`/`telemetry` van de gekoppelde communicator.
  `POST /messages/{id}/read` roept ook `notify_console` aan.

### Frontend
- **C:** `stores/console.ts`, `composables/useConsoleStream.ts`, `components/player/*` (`CommunicatorFigure`,
  `GuardianAvatar`, `MeterDial`, `EnergyGauge`, `ConsoleLamps`, `ConsoleMessages`, `ConsoleWaiting`, `QuestAlert`,
  `PlayerTopBar`, `consoleDisplay.ts` met `garbleMessage`). Views #10, #2 (`data-state`, `data-socket-status`), #11, `/start`.
  `frontend/e2e/player-screens.spec.ts` (alles gemockt; draait nu alleen met een eigen config zonder backend).
  Help `speler/*` op `published`.
- **D:** `stores/player.ts`, `views/SettingsView.vue` (#8), `components/devices/DeviceLinkCard.vue` (blok Koppeling op #9,
  met spelerlink `/c/<id>`, "Code wissen", modes rood/grijs/wit). Help `beheer/instellingen`, `apparaten/koppeling` (draft).

### Firmware en tools
- **E:** `head.{h,cpp}` (kop volgt `mode`, NVS via `config_store::loadMode/saveMode`), `voice.{h,cpp}` (LittleFS, WAV in
  stukjes, volume 40 %), `lib/wav`, `audio` (grotere DMA-buffer, `beep`, `writeSpeaker`), `led_ring` (`busy`, `paintHead`),
  `commands.cpp` (`play_phrase` echt, dedup op commando-id). `tools/make_phrases.py` (engine `say`, ringmodulatie 70 Hz),
  WAV's in `firmware/data/phrases/`. Simulator volgt `mode` en logt "🔊 <tekst>". Onbekende zin → `invalid_args`
  (contract-enum), geldige zin zonder WAV → `not_found`.
- Dev-bord `firebeetle` heeft de firmware en LittleFS van track E en staat op `unlinked`. `FIRMWARE_VERSION` staat nog op 0.4.2.

### Nog open (voor fase 3)
1. `firmware/platformio.ini`: `FIRMWARE_VERSION` naar 0.5.0.
2. Tokens `--element-water` en `--element-wind` ontbreken (track C gebruikt een terugval).
3. `map.svg` bevat het adres in de `aria-label`; voor de speler zonder adres serveren.
4. `player-screens.spec.ts` heeft een Playwright-project zonder backend nodig.
5. Opruimen: `setLoginCode`/`unlinkDevice` naar `services/devices.ts`; één vertaling van het maatje (`SettingsView`
   `BUDDY_NAMES` en track C); alias `Iot` naar `deps.py`; `devtools._request` publiek maken voor `provision_device.py`.
6. `05-api-en-toegang.md`: "Wie spreekt wanneer", `invalid_args` voor onbekende zin, 4403, 204-antwoorden.
7. Palet van de spelerschermen: de mockups gebruiken "Runen van Overzij" (bruin-goud), de tokens "nacht-rood-goud" →
   open vraag voor de gebruiker.

## Stand na fase 3 (Integratie) – klaar

Commits `bb68f2b`…`f00a7c1`. Op `f00a7c1`: pytest 747 groen (4 skipped), ruff schoon, lint/build OK, `npm run test`
3× 555 groen, e2e 3× 19/19, `pio run -e dev/prod/ota` OK, native 46 groen.

- **Firmware 0.5.0** via OTA op het dev-bord `firebeetle`; staat op `unlinked`, nog zonder `login_code` in de database van de gebruiker.
- **Tokens** `--element-water` en `--element-wind` (licht/donker), regel erbij in `.claude/rules/design-rules.md` (akkoord gebruiker nodig).
- **Backend:** speler krijgt `map.svg` met `aria-label="Kaart van je erf"`; alias `Iot` in `deps.py`; `devtools.api_request`;
  een nieuw apparaat publiceert meteen `unlinked`; `/console/stream` vangt een verdwenen browser netjes af.
- **Frontend:** `services/devices.ts` met `setLoginCode`/`unlinkDevice`; één vertaling van het maatje.
- **E2E:** `frontend/e2e/onboarding.spec.ts` in Playwright-project `flows` (na `chrome`; los: `--project=flows --no-deps`);
  `E2E_FRONTEND_ONLY=1` draait alleen Vite en `player-screens.spec.ts`.
- **Ontwerp:** `05-api-en-toegang.md` en `03-hardware…` bijgewerkt; foutcodetabel hierboven bijgewerkt (404-teksten, 4403).
- **Todo's:** opgelost `retained-mode-wissen-bij-verwijderen` (anders opgelost: nieuw apparaat publiceert `unlinked`).
  Open: `.todos/frontend/e2e/eigen-broker-voor-e2e.md`.
- **Open vragen:** nieuw `.docs/open-vragen/palet-spelerschermen.md` (aanbevolen: hele app naar "Runen van Overzij").
- **Nog open:** stop 2 (hardware-test door de gebruiker); `prettier --check e2e/` meldt een oude fout in `e2e/support/map.ts`.
