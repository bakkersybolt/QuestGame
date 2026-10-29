# Projectcontext: QuestGame

Dit project is gegenereerd met AppCreator CLI. De gekozen stack staat ook in `.appcreator.json`.

- **Categorie:** fullstack
- **Backend:** FastAPI (async, SQLAlchemy 2.0, Pydantic v2) in `backend/`
- **Frontend:** Vue 3 (Vite, TypeScript, Tailwind v4, shadcn-vue met reka-ui) in `frontend/`
- **Hardware:** ESP32 met PlatformIO (Arduino framework, C++), broncode in `firmware/src/`; gekoppeld aan de backend via de MQTT-broker Mosquitto (`mosquitto/`) volgens `contract/messages.json`
- **Database:** postgres

## Doel & scope

Een quest-game (werknaam QuestGame) voor kinderen van 8 tot 12 jaar die hen zonder telefoon naar buiten stuurt. Binnen geeft een doorlopend AI-verhaal (Claude) een quest. Daarna gaat het spel op slot, en het gaat pas verder als een zelfgebouwde ESP32-controller heeft gemeten dat de quest buiten echt is gedaan. De eerste versie is een proof-of-concept met vier onderdelen: een speelveld tekenen, een quest genereren, de tijd buiten meten en rennen herkennen.

Het volledige ontwerp staat in `.docs/ontwerp/`.

## Commando's

- Alles starten met gecombineerde logs: `appcreator dev` (of `./dev.sh`)
- Backend starten: `cd backend && .venv/bin/uvicorn app.main:app --reload --port 8200`
- Backend testen: `cd backend && .venv/bin/pytest` (er zijn nog geen tests; zie de skill `test-engineer`)
- API-documentatie: http://localhost:8200/docs, alle routes staan onder `/api/v1`
- Frontend starten: `cd frontend && npm run dev` (http://localhost:5300)
- Frontend controleren: `cd frontend && npm run lint && npm run build`
- Frontend testen: `cd frontend && npm run test`
- TypeScript-types uit de API genereren: `cd frontend && npm run generate:types` (de backend moet draaien)
- Database starten: `docker compose up -d postgres` (poort via `POSTGRES_PORT` in `.env` in de projectroot)
- Poorten tonen of opnieuw toewijzen: `appcreator ports` / `appcreator ports --reassign`
- Firmware compileren: `cd firmware && pio run -e dev` (en `-e prod`); tests op de laptop: `cd firmware && pio test -e native`
- Firmware flashen via USB: `appcreator flash` (doet de gebruiker)
- Firmware via OTA naar het dev-bord: `appcreator flash --env ota` (mag een agent, zie de skill `esp32-development`)
- Apparaat instellen via USB: `backend/.venv/bin/python tools/provision_device.py --name "<naam>"`
- Zonder hardware: `backend/.venv/bin/python tools/simulate_device.py`
- Contract controleren: `cd backend && .venv/bin/pytest tests/test_contract.py`

## Poorten

Deze app heeft een eigen poortblok, zodat hij naast andere apps en worktrees kan draaien. De waarden staan in `.env` in de projectroot; gebruik nooit de standaardpoorten van FastAPI, Vite of PostgreSQL.

<!-- appcreator:ports:start -->
| Onderdeel | Poort |
| :--- | :--- |
| Frontend (Vite) | 5300 |
| Backend (FastAPI) | 8200 |
| Backends van agents in worktrees | 8201–8209 |
| PostgreSQL | 5434 |
| MQTT-broker (Mosquitto) | 1885 |
| E2E-tests (backend / frontend) | 8210 / 5310 |
<!-- appcreator:ports:end -->

## Stand van de gegenereerde code

- Tabellen worden bij het opstarten aangemaakt met `create_all`. Er is nog geen Alembic-setup; zie de skill `database-architect` als die is geïnstalleerd.
- CORS, `DEBUG` en het databasewachtwoord staan op ontwikkelwaarden en zijn niet geschikt voor productie.

## Waar staat wat

| Map of bestand | Inhoud | Bijgehouden met |
| :--- | :--- | :--- |
| `CLAUDE.md` | Deze projectcontext: stack, commando's, afspraken | met de hand, na akkoord |
| `.claude/rules/` | Regels per onderdeel van de code | met de hand, na akkoord |
| `.claude/skills/` | Skills voor terugkerende taken | `appcreator add-skill` |
| `.docs/ontwerp/` | Het ontwerp, één bestand per onderdeel (index in `README.md`) | skill `brainstorm-architect` |
| `.docs/sprints/` | `overzicht.md` met de bouwvolgorde, en per sprint een map met bouwplan en verslagen | skill `sprint-plan` |
| `.docs/open-vragen/` | Beslissingen die nog genomen moeten worden, één bestand per vraag | skill `open-vragen` |
| `contract/messages.json` | Berichten en topics tussen firmware en backend | skill `device-koppeling` |
| `firmware/` | ESP32-firmware (C++, PlatformIO) | skill `esp32-development` |
| `tools/` | Simulator en instelscript voor apparaten | skill `device-koppeling` |
| `.todos/` | Werk dat later moet gebeuren, in dezelfde mappenstructuur als de code | skill `todo-beheer` |
| `docs/` | Technische documentatie: hoe de app nu werkt, voor een ontwikkelaar die het overneemt | skill `documentatie` |
| `frontend/src/content/help/` | Hulpartikelen voor gebruikers, getoond in de app onder `/help` | skill `documentatie` |

`.docs/` beschrijft wat er gebouwd moet worden en hoe het bouwen ging; `docs/` beschrijft hoe de app nu werkt.

## Taalconventie

Alle code is in het Engels: modellen, tabellen, velden, enum-waarden, endpoints, functies, variabelen en codecommentaar. Alleen teksten die de gebruiker ziet zijn Nederlands; die vertaalt de frontend (bijv. status `in_progress` → "Bezig"). Documentatie, skills en verslagen zijn Nederlands.

## AI-skills

Skills voor terugkerende taken staan in `.claude/skills/`. Begin een nieuw project met `/init-project`.

Kom je tijdens een taak iets tegen dat buiten de scope valt, of vraagt de gebruiker iets als todo te noteren? Leg het dan vast in `.todos/` volgens de skill `todo-beheer`, in dezelfde mappenstructuur als de code. Los het niet ongevraagd op.

Werk je aan berichten, commando's of metingen tussen de ESP32 en de backend? Volg dan de skill `device-koppeling`: contract, backend, firmware en simulator veranderen samen. Agents compileren en testen de firmware, en mogen via OTA naar het dev-bord uploaden om zelf te zien of hij opstart; flashen via USB en de eindtest op het apparaat doet de gebruiker.

Stuit je op een onduidelijkheid of tegenstrijdigheid waar eerst een besluit over nodig is, of wil de gebruiker een vraag parkeren? Leg die vast in `.docs/open-vragen/` volgens de skill `open-vragen`.

De vaste volgorde is `/init-project`, dan `/brainstorm-architect` (ontwerpsessie) en daarna per sprint `/sprint-plan`: eerst het sprintbouwplan voorbereiden, dan de sprint uitvoeren. Lees `.docs/ontwerp/` en `.docs/sprints/` voordat je functies bouwt of wijzigt. Voor één losse plak buiten een sprint is er `/feature-builder`.

## Werken in sprints

- Een sprint wordt uitgevoerd door één **leider-agent**: de sessie waarmee de gebruiker praat. Die verdeelt de fases over subagents (parallel in eigen git-worktrees waar dat kan), merget, controleert en houdt de gebruiker op de hoogte. Zie de skill `sprint-plan`.
- **Git per sprint:** de sprint begint op een schone `main` met de branch `sprint/<nr>-<onderwerp>` en eindigt met mergen naar `main`. Agents mogen zelf branches, commits, merges en worktrees beheren. **Pushen alleen na expliciet akkoord van de gebruiker.**
- **Documentatie van de app:** elke sprint sluit af met het bijwerken van `docs/` en de hulpartikelen door een documentatie-agent (skill `documentatie`). Bouwende agents leggen tijdens een fase al het minimale vast: `meta.help` en een conceptartikel bij een nieuwe route, een regel in `docs/configuratie.md` bij een nieuwe instelling.
- **Sprintdocumentatie:** elke sprint heeft een map `.docs/sprints/sprint-<nr>-<onderwerp>/` met `bouwplan.md` (plan en "Stand na fase N"), een faseverslag per fase en een sprintverslag. `.docs/sprints/overzicht.md` houdt bij welke sprints en plakken af zijn.

## Parallelle sessies: elk een eigen worktree

Er werken vaak meerdere sessies tegelijk aan dit project. De hoofdmap staat op `main` en is alleen voor mergen; daar wordt niet gebouwd.

- **Bouw je iets buiten een sprint** (todo, fix, styling), start dan in een eigen worktree naast de hoofdmap: `git worktree add ../questgame-<onderwerp> -b <type>/<onderwerp> main`. Link de afhankelijkheden in plaats van ze opnieuw te installeren: `ln -s <hoofdmap>/backend/.venv backend/.venv` en `ln -s <hoofdmap>/frontend/node_modules frontend/node_modules`, en kopieer `backend/.env` en `.env`.
- **Eigen poort en testdatabase:** start de backend in een worktree op een eigen poort uit het agentblok (8201–8209) en wijs de frontend ernaar met `VITE_PROXY_TARGET=http://localhost:<poort>`. Zet in de `backend/.env` van je worktree een eigen `TEST_DATABASE_URL` (naam met "test", bijv. `questgame_<onderwerp>_test`).
- **Controleer eerst `git status`.** Staan er wijzigingen die niet van jou zijn, raak ze dan niet aan (niet committen, niet weggooien, niet van branch wisselen) en meld het aan de gebruiker.
- **Klaar:** mergen naar `main` in de hoofdmap (na akkoord), daarna de branch verwijderen en de worktree opruimen met `git worktree remove`. Pushen alleen na expliciet akkoord.

## Leerdoel: software bouwen met agents

Naast de app zelf is het doel dat de gebruiker leert software te ontwikkelen door agents zoveel mogelijk automatisch te laten bouwen en testen. Help daar actief bij:

- **Geef tips** als iets beter, sneller of betrouwbaarder kan in deze werkwijze: skills, rules, deze projectcontext, prompts aan subagents, parallel werken, hooks, tests, CI of permissies. Kort en concreet, met waarom, onder een kopje "Tip werkwijze" aan het eind van je antwoord. Alleen als het echt iets oplevert.
- **Liever automatisch dan handmatig:** moet de gebruiker iets controleren of doen wat een agent, test of controle ook kan, zeg dat en stel voor hoe.
- **Leg voor, voer niet ongevraagd door:** wijzigingen aan skills, rules, hooks of deze projectcontext alleen na akkoord. Kan het later, maak dan een todo in `.todos/` (skill `todo-beheer`).
- **Evalueer per sprint:** elk faseverslag en sprintverslag bevat een evaluatie van de werkwijze met verbetervoorstellen; de gebruiker kiest bij het afsluiten welke direct worden doorgevoerd (skill `sprint-plan`).

## Productieserver

De app draait in productie op de hobbyserver (https://aaronbakker.nl) en wordt uitgerold met een push naar `main` (skill `hobbyserver-deploy`). **Pushen naar `main` = live zetten:** alleen na expliciet akkoord.

**Ontwikkelfase:** zolang `DEPLOY_ENABLED=false` staat in `deploy/app.env`, wordt er niet gedeployd. De workflow "Build & deploy" staat dan in GitHub uit, dus een push naar `main` zet niets live. Live zetten gaat via stap 0 van de skill `hobbyserver-deploy`.

@deploy/SERVER.md
