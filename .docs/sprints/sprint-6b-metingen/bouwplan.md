# Sprint 6b – Metingen: bouwplan

Overdrachtsdocument voor de fases van sprint 6b. De sprint wordt uitgevoerd door een leider-agent die de fases aan
subagents geeft (skill `sprint-plan`, mode 4). Start met: *"/sprint-plan uitvoeren sprint 6b"*.

Plakken uit [`overzicht.md`](../overzicht.md): 32 Spelgebeurtenissen en geen tijdgrens, 33 Tijdlijn, 34
Spelinstellingen in versies, 35 Proefberekening en alles herberekenen. Plak 36 (drempels voor rennen naar de
communicator) valt buiten deze sprint. Verslagen per fase en van de sprint staan in deze map.

## Doel van de sprint

De beheerder opent #12 Metingen en ziet op één tijdas wat de communicator mat, wat de backend ervan maakte (buiten-score,
renstukken, rondjes) en wat het kind merkte (energie, opdrachten, berichten, kop). Daarna stelt hij de spelinstellingen
bij met een proefberekening, slaat ze op als nieuwe versie en past ze desgewenst toe op alle rondjes. Ontwerp:
[`09-metingen.md`](../../ontwerp/09-metingen.md), schets [`schetsen/metingen.html`](../../ontwerp/schetsen/metingen.html).

**Klaar als**: met de simulator (`tools/simulate_device.py`, scenario een middag) toont #12 de tegels "Nu", de
sensorbanen, het rondje, de renstukken, de energietrap en de kolom Hierna, live bijgewerkt; een gewijzigde wifi-grens
geeft in de proefberekening oud tegenover nieuw, en opslaan met "Ook alle bestaande rondjes" herberekent de rondjes
(niet de energie) en zet hun `settings_version`. Stroom "Metingen bekijken en spelinstellingen bijstellen" in
`06-schermen.md`.

## Huidige situatie

Startpunt is `main` (sprint 6 staat er volledig op; alleen de hardwarestop van sprint 6 door de gebruiker staat open).

- **Vaste waarden in de code** (worden spelinstellingen):
  - `backend/app/services/outdoor_score.py`: `OUTDOOR_THRESHOLD`, `WEIGHT_*`, `SATS_FULL`, `SATS_HALF`,
    `WIFI_WEAK_DBM`, `TEMP_MAX_DIFF_C`, `HUMIDITY_MAX_DIFF`;
  - `backend/app/services/outings.py`: `MAX_GAP_MINUTES`, `MIN_OUTDOOR_MINUTES`, `MAX_GAP_SECONDS`;
    `cut_outings(close_after=…)`;
  - `backend/app/services/evaluation.py`: `RUN_TOLERANCE_S`;
  - `backend/app/services/quest_catalog.py`: `ONBOARDING_QUEST_REWARD`, `ONBOARDING_SERIES`, `FIRST_CONTACT_ENERGY`;
    startenergie `START_COMM_ENERGY` (gebruikt in `player_setup.py`, `onboarding.py`);
  - `backend/app/services/log_sync.py`: `RECEIVING_IDLE_MINUTES`;
  - `backend/app/core/config.py`: `OUTING_CLOSE_INDOOR_MINUTES` (5), `LOG_KEEP_DAYS` en `TELEMETRY_KEEP_DAYS` (30).
- **Opruimen:** `prune_telemetry` (`backend/app/iot/handlers.py`) en `prune_log_chunks` (`log_sync.py`), aangeroepen
  vanuit `backend/app/iot/service.py`.
- **Waar het spel verandert** (nu zonder geschiedenis): `evaluation.py` (`_apply_first_time`, `_write_fully_charged`),
  `onboarding.py` (koppelen, reset, ontkoppelen; `device.mode`), `first_contact.py` (`write_first_contact`:
  `revealed_at`, berichten), `compass.py` (testopdracht openen/afbreken).
- **Herberekenen bestaat:** `POST /outings/{id}/evaluate` (`endpoints/outings.py`, `evaluation.evaluate_outing`)
  verandert meting, `fraction` en `passed`, niet de energie.
- **Live:** `/devices/stream` met `useDeviceStream.ts`; berichten `outing` en `log_chunk`.
- **Frontend:** beheermenu in `frontend/src/components/layout/useNavigation.ts`; `@unovis/vue` aanwezig, ECharts nog
  niet. Geen view voor metingen.
- Laatste migratie: `0008_outings.py`.
- Open vraag: [`energie-na-herberekenen.md`](../../open-vragen/energie-na-herberekenen.md) (tot een besluit: optie 1).

## Gewenste situatie

- **Flow**: #12 Metingen (beheer) zoals in `09-metingen.md`; klik op een rondje opent #7.
- **Regels**:
  - `game_events` alleen toevoegen, nooit wijzigen. Elke wijziging van energie, opdracht, bericht, onthulling en
    `device.mode` en elke reset geeft een gebeurtenis, in dezelfde transactie als de wijziging.
  - Spelinstellingen: definities in de code, gekozen waarden in `game_settings`; precies één actieve versie; zonder rij
    versie 0 = standaarden. Een versie wordt nooit gewijzigd of verwijderd; terugzetten maakt een nieuwe versie.
  - Herberekenen (één rondje of alle) verandert nooit energie of opdrachten (open vraag, optie 1). Rondjes die nog
    `receiving` zijn worden overgeslagen en geteld.
  - Geen tijdgrens: `*_KEEP_DAYS` = 0 betekent nooit opruimen (nieuwe standaard).
- **Datamodel**: `game_events`, `sensor_minutes`, `game_settings`, `outing_results.settings_version`
  (`04-datamodel.md`).
- **UI**: #12 Metingen, route `/metingen`, tab Instellingen via `?tab=instellingen`.

## Buiten scope

- Plak 36 (drempels rennen naar de communicator, retained `settings`): na sprint 7, plak 20.
- Energie achteraf aanpassen bij herberekenen (open vraag).
- Alarmen, export, meerdere spelers vergelijken (`09-metingen.md`, "Buiten de scope").

## Werkafspraken (gelden voor elke fase)

- Lees eerst `CLAUDE.md` en `.claude/rules/*.md`. **Alle code in het Engels** (identifiers, enums, comments,
  commits); alleen teksten voor de gebruiker in het Nederlands. Geen `any`, geen suppressies zonder toelichting.
- Problemen buiten de scope gaan als todo in `.todos/` (skill `todo-beheer`). Onduidelijkheden die een besluit
  vragen gaan in `.docs/open-vragen/` (skill `open-vragen`).
- **Projectbestanden:** wijzig `.claude/` (rules, skills, hooks), `CLAUDE.md` en deze werkafspraken niet; stel een
  wijziging voor in je rapport.
- **Git:**
  - De sprint draait op `sprint/6b-metingen`, vanaf `main`.
  - Parallelle tracks werken in een eigen worktree op `sprint-6b/fase-<n>-<track>` en committen alleen daar. Alleen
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
    - `backend/app/services/quest_catalog.py`, `backend/app/services/game_settings_defs.py`,
      `backend/app/services/game_events.py`;
    - `backend/app/services/outdoor_score.py`, `backend/app/services/outings.py`,
      `backend/app/services/evaluation.py` (alleen fundament: instellingen erdoorheen leiden);
    - `backend/tests/factories.py`, `backend/tests/conftest.py`, `backend/tests/test_roles.py`.
  - Frontend:
    - `frontend/src/router/routes.ts`, `frontend/src/types/**`, `frontend/src/components/layout/**`;
    - `frontend/src/services/metrics.ts`, `frontend/src/services/gameSettings.ts`, `frontend/src/test/**`;
    - `frontend/src/composables/useDeviceStream.ts`;
    - `frontend/src/components/ui/**`, `frontend/package.json`, `frontend/package-lock.json`.
  - Docs: `docs/README.md`, `docs/configuratie.md`, `frontend/src/content/help/categories.json`.
- Elke modelwijziging krijgt een Alembic-migratie; test hem op een testdatabase (zie "Lokaal testen").
- Na schema- of routewijzigingen: types genereren
  (`npx openapi-typescript http://localhost:<poort>/openapi.json --output src/types/schema.d.ts`).
- Controles: backend `.venv/bin/pytest` en `.venv/bin/ruff check .`; frontend `npm run lint` (draait
  `vue-tsc --build --force`), `npm run build` en `npm run test`. Voeg geen nieuwe meldingen toe.
- **Shell in worktrees:**
  - Geen `cd x && y` of `cd x; y`, geen `git -C`, geen heredocs, geen shell-lussen (de hook
    `.claude/hooks/worktree-shell-guard.py` weigert die met uitleg).
  - Eén frontend-testbestand: `npm --prefix frontend run test -- <bestand>`.
  - Backend vanuit de root van een worktree:
    `backend/.venv/bin/pytest --rootdir=backend -c backend/pyproject.toml backend/tests`.
  - Nooit twee pytest-runs tegelijk op dezelfde testdatabase.
  - Geen pipe (`| tail`) achter een testcommando waarvan de uitkomst telt.
- **`appcreator`** is een shell-alias: roep het vanuit een agent aan via het volledige pad (verbetering sprint 6).
- **Snapshots:** start een testbackend voor `tools/api_snapshot.py` altijd met `EXTERNAL_FIXTURES_DIR`, zodat
  Open-Meteo nooit echt wordt aangeroepen (verbetering sprint 6).
- **Geen zware taken naast elkaar:** e2e niet tegelijk met een commit (de pre-commit-hook draait de hele suite) of een
  andere testrun.
- **Processen:** stop elk proces dat je start (uvicorn, vite, browser, simulator) voordat je rapporteert en drop je
  testdatabase; noem de PID's in je rapport.
- Schrijf tests bij wat je bouwt (skill `test-engineer`); een fase is pas klaar als de controles slagen.
  Testbestanden:
  - frontend: `__tests__/<Naam>.spec.ts` naast het component;
  - backend: `backend/tests/test_<onderwerp>.py`.
- **Privacy:** er komen geen posities bij; #12 en alle nieuwe endpoints zijn alleen voor de beheerder.
- Documentatie (skill `documentatie`, "Tijdens een fase"):
  - nieuwe route → `meta.help` en een conceptartikel in `frontend/src/content/help/`;
  - nieuwe configuratievariabele → `docs/configuratie.md`;
  - nieuw CLI-commando of beheertaak → `docs/beheer.md`.

  Grenzen: hooguit 400 woorden per doc in `docs/`, hooguit 250 woorden per hulpartikel; elk doc in de index.
- Na elke fase schrijft de leider "Stand na fase N" in dit document en een faseverslag
  `verslag-fase-<n>-<titel>.md` in deze map.
- **Poorten:** Postgres **5434**, backend **8200**, frontend **5300**; testbackends van agents **8201–8209**
  (track A 8201, B 8202, C 8203, D 8204, E 8205), end-to-end op **8210/5310**.

### Lokaal testen zonder de database van de gebruiker te raken

1. Testdatabase: `docker exec questgame-postgres createdb -U postgres questgame_<naam>_test`
   (de naam moet "test" bevatten).
2. Testbackend: `DATABASE_URL=postgresql+asyncpg://postgres:postgrespassword@localhost:5434/questgame_<naam>_test .venv/bin/uvicorn app.main:app --port <8201+>`.
3. Ruim daarna op: testbackend stoppen, `docker exec questgame-postgres dropdb -U postgres questgame_<naam>_test`.

## Besluiten (afgestemd met de gebruiker)

- **Scope**: plak 32–35. Plak 36 komt na sprint 7 (plak 20).
- **Sprint 6**: 6b start nu; de hardwarestop van sprint 6 doet de gebruiker los, daarna wordt sprint 6 afgevinkt.
- **Tijdlijn**: Apache ECharts via `vue-echarts`, meerdere `grid`s onder elkaar met gekoppelde x-as en
  `axisPointer.link` voor de kruisdraad; alleen de gebruikte onderdelen importeren (tree-shaking). Alleen in de
  beheerpagina (lazy route), niet in de spelerschermen.
- **Buiten-score in `sensor_minutes`**: opgeslagen met de actieve instellingen; herberekend bij opslaan met
  `recalculate: "all"`, niet bij "Alleen nieuwe rondjes".
- **Energie bij herberekenen**: optie 1 uit de open vraag (nooit achteraf).
- **Kop #10 "Communicator gevonden"** (open vraag uit fase 3): optie 1, de paneelstijl blijft; de e2e-tests wachten op
  `data-testid="connect-view"` en het hulpartikel `speler/verbinden.md` noemt de kop niet meer.
- **Gedrag gelijk houden**: het doorleiden van de vaste waarden via een instellingenobject (fundament) verandert niets;
  de bestaande tests van sprint 6 blijven ongewijzigd groen (alleen aanroepen met een extra argument mogen wijzigen,
  geen verwachte waarden).

## Fase 1 – Fundament (sequentieel)

**Doel**: datamodel, spelgebeurtenissen, instellingendefinities en de contracten vastleggen waar de tracks op bouwen.

#### Datamodel (migratie `0009_metrics`)

- Modellen `GameEvent` (`backend/app/models/game_event.py`), `SensorMinute` (`backend/app/models/sensor_minute.py`),
  `GameSettings` (`backend/app/models/game_settings.py`), `OutingResult.settings_version` (int, standaard 0), volgens
  `04-datamodel.md`. `GameEventKind` als StrEnum.
- Backfill in de migratie: `quest_opened` (`quests.created_at`), `quest_completed`/`quest_partial`/`quest_cancelled`
  (afsluitmoment uit `outing_results`/`updated_at`), `energy_changed` uit `outing_results.energy_gained` op volgorde
  (startenergie reconstrueren vanaf `START_COMM_ENERGY`), `message_received`, `guardian_revealed`. Geen
  `mode_changed`-historie (niet bekend). Test in `backend/tests/test_migrations.py` met data.

#### Spelgebeurtenissen

- `backend/app/services/game_events.py`: `record_game_event(db, player_id, kind, *, occurred_at, …)` (voegt toe in de
  lopende transactie) en `publish_game_event(hub, event)` (`{"type":"game_event", …}` op `/devices/stream`), met
  `build_game_event_read`.
- Bijwerkmomenten (fundament legt alle aanroepen):

  | Moment | Bestand → functie | Gebeurtenis |
  | :--- | :--- | :--- |
  | Energie na beoordeling | `evaluation.py` → `_apply_first_time` | `energy_changed`, `quest_completed`/`quest_partial`, `quest_opened` (vervolg) |
  | Volledig opgeladen | `evaluation.py` → `_write_fully_charged` | `message_received` |
  | Kop wisselt | `evaluation.py` (mode na energie), `onboarding.py` (koppelen, ontkoppelen, reset) | `mode_changed` |
  | Koppelen/onboarding | `onboarding.py` | `quest_opened`, `message_received`, `energy_changed` (start) |
  | Reset | `onboarding.py` → reset | `onboarding_reset` |
  | Eerste contact | `first_contact.py` → `write_first_contact` | `guardian_revealed`, `message_received` |
  | Testopdracht | `compass.py` | `quest_cancelled`, `quest_opened` |

  Publiceren na de commit, op dezelfde plek waar nu `outing`/`console` gepubliceerd wordt.

#### Spelinstellingen

- `backend/app/services/game_settings_defs.py`: per instelling `key`, `group`, `default`, `min`, `max`, `step`, `unit`,
  `label` en `help` (Nederlands, voor het scherm), voor de groepen Buiten-score, Rondjes, Renstukken en Energie uit
  `09-metingen.md` (incl. `outing_close_indoor_minutes` en `receiving_idle_minutes`; de reeks "verder opladen" als
  beloningen per stap). Een frozen dataclass `GameSettingsValues` met `defaults()`.
- `async def active_settings(db) -> tuple[int, GameSettingsValues]` (versie 0 = standaarden zonder rij) in
  `game_settings_defs.py`.
- Doorleiden zonder gedragswijziging: `outdoor_score`, `outings` (`cut_outings`, `measure_lines`), `evaluation`
  (`assess`, `energy_for`, de reeks) en `quest_catalog` lezen hun waarden uit een meegegeven `GameSettingsValues`;
  `evaluate_outing` zet `outing_results.settings_version`. `OUTING_CLOSE_INDOOR_MINUTES` verdwijnt uit `config.py`
  (regel in `docs/configuratie.md` weghalen of verwijzen naar #12).
- `LOG_KEEP_DAYS`/`TELEMETRY_KEEP_DAYS` standaard 0 = nooit opruimen (`iot/service.py` slaat het opruimen dan over);
  `docs/configuratie.md` bijwerken.

#### sensor_minutes-interface (stub, eigendom track A)

- `backend/app/services/sensor_minutes.py`: `async def update_for_chunk(db, device_pk, chunk) -> None`,
  `async def rebuild(db, device_pk | None, settings) -> int`, `async def rescore(db, settings) -> int`; nu
  `NotImplementedError` behalve een no-op `update_for_chunk`, zodat de aanroep in `log_sync.store_chunk` al in het
  fundament staat.

#### API (stubs, 501)


| Methode | Pad | Wie mag | Router | Track |
| :--- | :--- | :--- | :--- | :--- |
| GET | `/metrics/now` | beheerder | `endpoints/metrics.py` | B |
| GET | `/metrics/timeline` | beheerder | `endpoints/metrics.py` | B |
| GET | `/settings/game` | beheerder | `endpoints/game_settings.py` | C |
| GET | `/settings/game/versions` | beheerder | `endpoints/game_settings.py` | C |
| POST | `/settings/game/preview` | beheerder | `endpoints/game_settings.py` | C |
| PUT | `/settings/game` | beheerder | `endpoints/game_settings.py` | C |
| POST | `/settings/game/versions/{version}/restore` | beheerder | `endpoints/game_settings.py` | C |

- Schema's in `backend/app/schemas/metrics.py` en `backend/app/schemas/game_settings.py` (volledig, niet als stub).
  `TimelineRead`: `from`, `to`, `resolution`, `sensors` (lijst tijdvakken met per sleutel `avg/min/max`, `activity`,
  `steps`, `weather`), `derived` (`outdoor_score` per tijdvak, `runs` met `start`, `end`, `counts`, `outings` met
  `status`), `game` (`state_at_from` + `events`), `upcoming` (lijst `{quest_type, instruction, reward}`).
- Rollentest: `test_roles.py` uitbreiden met alle nieuwe routes (speler → 403).
- Contracttests: `backend/tests/test_contract_metrics.py` (track B) en `backend/tests/test_contract_game_settings.py`
  (track C), die 501 verwachten.

*Foutcodetabel* (enige bron voor statuscodes, ook voor e2e)

| Endpoint | Fout | Code | Wat de gebruiker ziet |
| :--- | :--- | :--- | :--- |
| alle | geen cookie / speler | 401 / 403 | generieke tekst (`useApiError`) |
| `GET /metrics/timeline` | `from` ≥ `to`, onbekende `resolution` | 422 | generieke tekst (de UI maakt dit niet) |
| `GET /metrics/timeline` | `device` bestaat niet | 404 | `messages`: "Deze communicator bestaat niet meer." |
| `POST /settings/game/preview`, `PUT /settings/game` | waarde buiten bereik, onbekende sleutel | 422 | veldfout per sleutel via `useFormFeedback` (`loc` = `["body","values",<key>]`), tekst uit de frontend met min–max uit de definitie |
| `PUT /settings/game` | `note` > 200 tekens | 422 | veldfout bij Notitie |
| `POST …/versions/{version}/restore` | versie bestaat niet | 404 | `messages`: "Deze versie bestaat niet." |

#### Gedeelde weergaveregels

- Tijden in UTC uit de API, weergave in `Europe/Amsterdam`. Buiten-score op 2 decimalen, `fraction` op 4 (zoals nu).
- Resolutie standaard: ≤ 1 dag → `minute`, ≤ 7 dagen → `15m`, ≤ 31 dagen → `hour`, anders `day`; backend en frontend
  gebruiken dezelfde tabel (`default_resolution` in de backend, gespiegeld in `services/metrics.ts`).
- Proefberekening: rondjes die van `passed` veranderen eerst, daarna nieuwste eerst.

#### Frontend

- `echarts` en `vue-echarts` installeren.
- Route `/metingen` (`name: 'metrics'`, lazy, `meta.help`) met een lege `frontend/src/views/metrics/MetricsView.vue`;
  menu-item "Metingen" in het beheermenu tussen Rondjes en Apparaten (`useNavigation.ts`). Lege stub
  `frontend/src/components/metrics/settings/GameSettingsPanel.vue` (daarna eigendom van track E).
- Services `frontend/src/services/metrics.ts` en `frontend/src/services/gameSettings.ts`; types gegenereerd.
- `useDeviceStream.ts` kent het bericht `game_event` (getypt); `FakeWebSocket` in `frontend/src/test/` kan het sturen.
- Fixtures per schermstand in `frontend/src/test/fixtures/metrics.ts`: geen data, een middag met één rondje
  (evaluated) en een rondje dat nog `receiving` is, communicator offline; instellingen versie 0 en met twee versies;
  een proefberekening met één rondje dat van uitkomst verandert.

#### Docs en testhulpen

- Index in `docs/README.md` voor `docs/onderdelen/metingen.md` en `docs/onderdelen/spelinstellingen.md` (stubs);
  conceptartikel `frontend/src/content/help/beheer/metingen.md`.
- `backend/tests/factories.py`: scenario "middag met rondje" (logstukken uit `fixtures/log_chunks/`, beoordeeld,
  met gebeurtenissen) en `make_game_settings(values, version)`.
- Gedragscontrole: draai de volledige backendsuite vóór en na het doorleiden; noem in het rapport dat geen verwachte
  waarde in bestaande tests is gewijzigd.

## Fase 2 – Tracks (parallel)

**Doel**: de vier plakken bouwen op het vastgelegde contract.

### Track A – sensor_minutes (plak 32)

- Eigendom: `backend/app/services/sensor_minutes.py`, `backend/app/services/log_sync.py`,
  `backend/app/cli/rebuild_sensor_minutes.py` (nieuw), `backend/tests/test_sensor_minutes.py`,
  `backend/tests/test_log_sync.py`, `docs/beheer.md`
- `update_for_chunk`: de regels van het stuk per UTC-minuut samenvatten (`activity` `{s,w,r}`, `steps`, per
  `log_keys`-sleutel `avg/min/max`), upsert op `(device_pk, minute)` en samenvoegen met wat er al staat (een minuut
  kan over twee stukken lopen); `outdoor_score` en `weather` met de actieve instellingen (hergebruik
  `outings.build_minutes`).
- `rebuild` uit `log_chunks`; `rescore` herberekent alleen `outdoor_score` (voor track C).
- Beheercommando `python -m app.cli.rebuild_sensor_minutes [--device <id>]`, beschreven in `docs/beheer.md`.
- Tests: dubbel stuk geeft dezelfde minuten; volgorde van stukken maakt niet uit; rebuild = incrementeel resultaat.

### Track B – Metrics-API (plak 33)

- Eigendom: `backend/app/services/metrics.py`, `backend/app/api/v1/endpoints/metrics.py`,
  `backend/tests/test_metrics.py`, `backend/tests/test_contract_metrics.py`
- `GET /metrics/now`: communicator (online, laatste contact, firmware), energie met de laatste `energy_changed`, open
  opdracht met plek in de reeks en beloning, batterij (laatste `battery_pct`), sensoren die niet `ok` zijn.
- `GET /metrics/timeline`: `sensors` uit `sensor_minutes` (geaggregeerd per resolutie; test met rijen uit de factory,
  niet afhankelijk van track A) plus telemetrie; `derived` (buiten-score, renstukken via `outings.stretches` met de
  actieve instellingen, rondjes met status); `game` (stand bij `from` + gebeurtenissen); `upcoming` uit de reeks.
- Tests per resolutie, lege periode, periode zonder `device` (de enige communicator).

### Track C – Spelinstellingen (plak 34–35)

- Eigendom: `backend/app/services/game_settings.py`, `backend/app/api/v1/endpoints/game_settings.py`,
  `backend/tests/test_game_settings.py`, `backend/tests/test_contract_game_settings.py`
- GET (definities + waarden), versies met wijzigingen t.o.v. de vorige, PUT (nieuwe actieve versie, onder een lock
  zodat er precies één actief is), restore, preview (per rondje oud/nieuw: buitenseconden, renstukken, `fraction`,
  `passed`; filter `from`/`to`; niets opslaan, ook niet bij een fout halverwege), `recalculate: "all"` (alle
  afgesloten rondjes via de bestaande herberekening, `receiving` overslaan en tellen, daarna
  `sensor_minutes.rescore`).
- Tests: validatie per sleutel, terugzetten, preview laat de database ongewijzigd, `all` verandert de energie niet.
  `rescore` wordt in tests gemockt tot de merge met track A.

### Track D – #12 tegels en tijdlijn (plak 33)

- Eigendom: `frontend/src/views/metrics/MetricsView.vue` (+ spec), `frontend/src/components/metrics/now/*`,
  `frontend/src/components/metrics/timeline/*`, `frontend/src/composables/useMetricsTimeline.ts` (+ spec),
  `frontend/src/content/help/beheer/metingen.md`
- Tegels "Nu"; tijdlijn met ECharts (lagen Sensoren/Afgeleid/Spel, één x-as, kruisdraad, rondje als gearceerd vlak,
  lijnen "log binnen"/"beoordeeld"/"nu", kolom Hierna), periodekeuze, banen in-/uitklappen (localStorage in
  try/catch), live via `game_event`, `outing` en `log_chunk`; klik op een rondje → #7. Tabs Tijdlijn/Instellingen
  via `?tab=`; de tab Instellingen rendert het component van track E (`components/metrics/settings/GameSettingsPanel.vue`,
  in het fundament als lege stub aangemaakt).
- Bestaat de proefberekening (prop/emit van track E via `MetricsView`), dan als gestippelde tweede lijn in de banen
  Buiten-score en Renstukken.
- Tests tegen de fixtures uit fase 1; `data-socket-status` op de view.

### Track E – #12 tab Instellingen (plak 34–35)

- Eigendom: `frontend/src/components/metrics/settings/*`, `frontend/src/composables/useGameSettings.ts` (+ spec)
- Groepen met waarde, standaard, bereik, eenheid en uitleg; "Proberen" met voortgang en de tabel oud/nieuw;
  "Opslaan" met notitie en de keuze "Alleen nieuwe rondjes"/"Ook alle bestaande rondjes"; versielijst met
  "Terugzetten"; veldfouten volgens de foutcodetabel. Geeft het proefresultaat door (emit) voor de tijdlijn.

## Fase 3 – Integratie (sequentieel)

**Doel**: tracks samenvoegen, types genereren, fixtures tegen echte antwoorden houden en de stroom end-to-end testen.

- Merge in stappen: A + C (gedeelde `rescore`) → pytest/ruff; B → pytest/ruff; D + E → lint/build/test.
- `tools/snapshots/metrics.json` (simulator-middag, `now` + `timeline`) en `tools/snapshots/game_settings.json`;
  `tools/api_snapshot.py <scenario> --compare frontend/src/test/fixtures/metrics.ts`.
- E2E `frontend/e2e/metrics.spec.ts`: simulator speelt een middag → #12 toont het rondje, de renstukken en de
  energietrap, live; tab Instellingen: wifi-grens wijzigen → Proberen toont oud/nieuw → Opslaan met "Ook alle
  bestaande rondjes" → rondjes hebben de nieuwe versie, energie ongewijzigd; een waarde buiten bereik faalt volgens de
  foutcodetabel.
- Help-artikel definitief, `docs/onderdelen/metingen.md` en `spelinstellingen.md` via de documentatie-agent.

## Stand na fase 1 (Fundament) – klaar

### Datamodel
- Migratie `0009_metrics`, in Python geschreven zodat hij ook op SQLite draait. Nieuwe modellen: `game_event.py` (met `GameEventKind`), `sensor_minute.py` en `game_settings.py`. Nieuw veld `OutingResult.settings_version` (standaard 0).
- De migratie zet bestaande data om naar `game_events` (opdrachten, `energy_changed` vanaf start 5, `message_received`, `guardian_revealed`) en markeert ze met `detail.backfilled=true`. Er is geen historie van `mode_changed`.

### Backend
- `services/game_settings_defs.py`: 22 instellingen met `GameSettingsValues`, `DEFAULT_SETTINGS` en `active_settings(db)`. De reeks staat als `series_reward_1..3`. De waarden lopen door `outdoor_score`, `outings`, `evaluation`, `first_contact`, `onboarding` en `log_sync`.
- `evaluate_outing(..., game_settings=None)` zet `settings_version`.
- `OUTING_CLOSE_INDOOR_MINUTES` is uit `config.py` gehaald. `*_KEEP_DAYS` staat standaard op 0, wat betekent: nooit opruimen.
- `services/game_events.py`: `record_game_event`, `publish_pending_game_events(db, hub)` (verstuurt na de commit) en `build_game_event_read`.
- `services/sensor_minutes.py` is een stub: `update_for_chunk` doet nog niets maar wordt al aangeroepen vanuit `log_sync.store_chunk`; `rebuild` en `rescore` geven `NotImplementedError`.
- Testhulpen in `tests/factories.py`: `make_game_settings`, `make_afternoon_with_outing(db, with_receiving=False)`.

### API
- Stubs die 501 geven, alleen voor de beheerder: `/metrics/now`, `/metrics/timeline`, `GET`/`PUT /settings/game`, `/settings/game/versions`, `/settings/game/preview` en `/settings/game/versions/{version}/restore`.
- De schema's in `schemas/metrics.py` en `schemas/game_settings.py` zijn volledig. Extra velden: `TimelineOuting.evaluated_at`, `PreviewOuting.passed_changed` en `skipped_receiving`; telemetrie staat in `SensorSlot.values`.
- Contracttests in `test_contract_metrics.py` (track B) en `test_contract_game_settings.py` (track C).

### Frontend
- `echarts` en `vue-echarts` zijn geïnstalleerd.
- `types/metrics.ts`, `services/metrics.ts` (met `defaultResolution`) en `services/gameSettings.ts`.
- `useDeviceStream` kent `game_event` (`onGameEvent`).
- Fixtures in `test/fixtures/metrics.ts`.
- Route `/metingen` (`name: 'metrics'`) met menu-item, de stubs `views/metrics/MetricsView.vue` en `components/metrics/settings/GameSettingsPanel.vue`, en het conceptartikel `content/help/beheer/metingen.md`.

### Docs
- Concepten `docs/onderdelen/metingen.md` en `spelinstellingen.md`, opgenomen in de index.

### Bugfixes
- `test_console.py`: de test hing van de datum af en faalde daardoor (e628d61).

## Stand na fase 2 (Tracks) – klaar

### Backend
- **A** – `services/sensor_minutes.py`:
  - Een minuut wordt altijd opnieuw berekend uit de ruwe regels in `log_chunks`. Daardoor maakt het niet uit of een stuk dubbel binnenkomt of in welke volgorde.
  - `update_for_chunk`, `rebuild`, `rescore`, `refresh_session` en `summarise`.
  - `outdoor_score` is null in een minuut zonder signaal.
  - CLI: `python -m app.cli.rebuild_sensor_minutes [--device]`.
- **B** – `services/metrics.py` met `metrics_now` en `metrics_timeline`, en het endpoint `endpoints/metrics.py`.
  - Bij grove resoluties is de activiteit het gemiddelde aantal seconden per gemeten minuut (het schema laat maximaal 60 toe).
  - Een onbekende `device` geeft 404.
- **C** – `services/game_settings.py`: `read_settings`, `list_versions`, `save` (advisory lock), `restore`, `preview` (altijd een rollback) en `recalculate_all` (daarna `rescore`).

### Frontend
- **D** – `MetricsView` (tabs, `data-socket-status`), `components/metrics/now/NowTiles.vue`, `components/metrics/timeline/*` (ECharts met de SVG-renderer) en `useMetricsTimeline`.
- **E** – `GameSettingsPanel`, `PreviewTable` en `SettingsVersions`, met `useGameSettings`. Koppeling tussen de twee: `emit('preview', GameSettingsPreview | null)`.

### Controles na de merge
- Pytest: 1405 geslaagd. Ruff: geen meldingen.
- Frontend: lint en build geslaagd; 722 tests geslaagd.

### Nog open voor fase 3
1. De lijn "log binnen" ontbreekt: `TimelineOuting` heeft geen veld `log_received_at`.
2. `log_chunk` komt niet live binnen via `useDeviceStream`; de pagina ververst nu via `outing` en `game_event`.
3. De drempellijnen in de tijdlijn gebruiken vaste standaardwaarden in plaats van de actieve instellingen.
4. Terugzetten (`restore`) herberekent niets. De API heeft geen `recalculate`, en dat is in lijn met "Alleen nieuwe rondjes".
5. Het type `Recalculate` wordt niet geëxporteerd uit `types/metrics.ts`.
6. `update_for_chunk` haalt het weer op terwijl de transactie open staat (tot ongeveer 10 s bij een trage Open-Meteo).
7. De chunk van `MetricsView` is 584 kB. De route is lazy, dus alleen de beheerpagina laadt hem.

## Stand na fase 3 (Integratie) – klaar

### Besluiten
- (herzien in fase 3) Extra wens van de gebruiker: op het spelerscherm staat de knop "Metingen in nieuw venster" (`components/layout/MetricsWindowButton.vue`, in `App.vue`). Hij is alleen zichtbaar voor `role === 'admin'` op de schermen met `meta.layout === 'player'`.

### Backend
- `TimelineOuting.log_received_at`: het eerste logstuk van de sessie dat na `ended_at` binnenkwam (`metrics._log_received`).

### Frontend
- De tijdlijn heeft de lijn "log binnen".
- `useDeviceStream` geeft `onLogChunk` door, en de tijdlijn laadt daarop opnieuw.
- `Recalculate` wordt geëxporteerd.
- `schema.d.ts` is opnieuw gegenereerd.
- Het hulpartikel `beheer/metingen.md` is gepubliceerd.
- `timeline-chart` heeft testhaken: `data-outings`, `data-runs` en `data-energy`.

### Tests
- `frontend/e2e/metrics.spec.ts` (project `flows-last`): 3 scenario's, alle drie groen.
- Snapshots in `tools/snapshots/metrics.json` en `game_settings.json`: alles klopt.
- Pytest: 1405 geslaagd. Vitest: 727 geslaagd.

### Todo's
- `drempellijnen-uit-actieve-instellingen`
- `terugzetten-zonder-herberekenen`
- `weer-ophalen-buiten-transactie`

### Open vragen
- `e2e-kop-communicator-gevonden.md`: kapot sinds 4b3acac. Hierdoor faalt de volledige e2e-run (projecten `flows`/`flows-last`).
