# Sprint 1 – Basis en speelveld (sprintverslag)

Plan: [`bouwplan.md`](bouwplan.md). Faseverslagen: [fase 1](verslag-fase-1-fundament.md),
[fase 2](verslag-fase-2-tracks.md), [fase 3](verslag-fase-3-integratie.md).

## Samenvatting

De app heeft nu een eigen uitstraling: nacht-rood-goud, met Cinzel en Nunito, standaard donker en met een schakelaar
naar licht. Hij heeft een bovenbalk met het menu "Beheer" en staat achter één wachtwoord. De beheerder zoekt een adres
op, tekent het speelveld op de kaart, haalt plekken op uit OpenStreetMap en beheert ze. Daarmee werkt stroom A en is
succescriterium 1 gehaald.

## Opgeleverd

- [x] **1. Basis:**
  - inloggen met één wachtwoord, met een sessiecookie;
  - elke route behalve `/health` en `/auth/*` geeft 401 zonder cookie;
  - de WebSocket sluit zonder cookie met 4401;
  - de tokens voor licht en donker, de lettertypen, de bovenbalk met het menu Beheer, het hamburgermenu en de themaschakelaar;
  - een tijdelijk startscherm "Avontuur".
- [x] **2. Speelveld tekenen:**
  - een adres zoeken via de backend (Nominatim);
  - de grens tekenen en wijzigen met Leaflet en Geoman;
  - de backend controleert de grens: geldig en hooguit 25 km².
- [x] **3. Plekken in het speelveld:**
  - plekken ophalen uit OpenStreetMap (Overpass), zonder dubbelen en met hooguit 100 nieuwe per keer;
  - plekken aan- en uitzetten en hernoemen;
  - eigen plekken toevoegen en verwijderen;
  - plekken buiten een nieuwe grens gaan vanzelf uit.

## Uitproberen

1. Zet `APP_PASSWORD=<iets>` in `backend/.env`. Laat je hem leeg, dan staat de beveiliging lokaal uit, omdat `DEBUG` aan staat.
2. Start alles met `appcreator dev` en open http://localhost:5300. Je komt op `/inloggen`.
3. Log in. Kies in het tandwiel **Beheer** de optie **Speelveld**.
4. Zoek je adres. Teken met het veelhoekknopje links op de kaart de grens en klik **Opslaan**.
5. Klik **Plekken ophalen uit OpenStreetMap**. Dat kan tot een minuut duren, want Overpass is traag.
6. Zet een plek uit en weer aan en hernoem er een. Voeg via **Plek toevoegen** en een klik op de kaart een eigen plek toe, en verwijder die weer.
7. Probeer in het tandwiel het lichte thema. Maak het venster smal, dan verschijnt het hamburgermenu. Log daarna uit.

## Controles

| Controle | Resultaat |
| :--- | :--- |
| Backend `pytest` | 233 geslaagd |
| Backend `ruff check .` | geen meldingen |
| Frontend `npm run lint` | groen |
| Frontend `npm run build` | groen, geen waarschuwingen |
| Frontend `npm run test` | 208 geslaagd. In fase 3 3× achter elkaar 200/200, dus niets faalde maar soms |
| End-to-end stromen | stroom A geautomatiseerd in `test_flow_play_area.py` (Overpass gemockt) en met de hand in headless Chrome, tegen een echte backend en de echte Nominatim en Overpass |

## Documentatie

| Document | Wijziging | Waarom |
| :--- | :--- | :--- |
| `docs/onderdelen/inloggen.md` | toegevoegd | het wachtwoord, het cookie, `require_auth`, WebSocket 4401, de rem |
| `docs/onderdelen/speelveld.md` | toegevoegd | het datamodel, de regels en de geometrie van het speelveld |
| `docs/onderdelen/openstreetmap.md` | toegevoegd | Nominatim en Overpass: time-outs, rem, grenzen, offline tests |
| `docs/onderdelen/uitstraling-en-navigatie.md` | toegevoegd | de tokens, het themascript, de navigatie, de stijlbewaking |
| `docs/README.md`, `architectuur.md`, `testen.md` | gewijzigd | de index, de servicelaag en toegang, de testfixtures |
| `docs/beheer.md` | gewijzigd | `APP_PASSWORD` in `APP_SECRETS`, de inlogrem, nieuwe probleemregels |
| `docs/configuratie.md`, `lokaal-ontwikkelen.md` | gewijzigd | de nieuwe variabelen, lokaal inloggen |
| `frontend/src/content/help/aan-de-slag/inloggen.md` | gewijzigd, gepubliceerd | inloggen en de foutmeldingen |
| `frontend/src/content/help/aan-de-slag/welkom.md` | gewijzigd | het nieuwe startscherm, een link naar Speelveld |
| `frontend/src/content/help/speelveld/speelveld.md` | toegevoegd, gepubliceerd | een grens tekenen, een adres zoeken |
| `frontend/src/content/help/speelveld/plekken-ophalen.md` | toegevoegd | ophalen uit OpenStreetMap, aan/uit, hernoemen |
| `frontend/src/content/help/speelveld/eigen-plekken.md` | toegevoegd | eigen plekken toevoegen en verwijderen |

## Afwijkingen van het ontwerp

Alle afwijkingen zijn bijgewerkt in `.docs/ontwerp/`.
- **`play_areas.boundary` is nullable**, en het speelveld wordt bij het opstarten aangemaakt. Bijgewerkt in `04-datamodel.md`.
- **API en toegang:** er is een nieuw endpoint `GET /play-area/geocode?q=`. De cookiedetails, de rem voor alle clients samen en de WebSocket die na accepteren sluit met 4401 staan nu beschreven. Bijgewerkt in `05-api-en-toegang.md`.
- **Vuurrood in het donkere thema** is dieper (`oklch(0.57 0.21 28)`) met witte tekst, en rode tekst gebruikt het nieuwe token `--brand-primary-ink` (`text-primary-ink`); de design-guard verbiedt `text-primary`. Er zijn extra tokens bijgekomen (`highlight`, `on-error`, `element-*`), en succes is in het lichte thema donker goud. Bijgewerkt in `07-navigatie-en-uitstraling.md` (besluit van de gebruiker bij het afsluiten, merge `cafda79`).
- **Time-outs:** Overpass krijgt 60 s in de backend. De frontend wacht 75 s op het ophalen en 20 s op het zoeken van een adres.
- **Schermen en stroom A:** de kaart start op het midden van Nederland, en de toestanden van #5 staan erin zoals ze gebouwd zijn. Bijgewerkt in `02-…` en `06-schermen.md`.

## Open vragen en todo's

- **Open vraag:** `tekstkleur-op-vuurrood-donker-thema` (tijdelijk optie 1) is aan het eind van de sprint beantwoord met optie 2: witte tekst op een dieper rood, plus het token `--brand-primary-ink`. Het besluit staat in het bouwplan onder "Besluiten" en in `.docs/ontwerp/07-navigatie-en-uitstraling.md`; het vraagbestand is verwijderd.
- **Nieuwe todo's:**
  - `.todos/backend/app/services/http-fout-en-client-naar-gedeelde-plek.md`
  - `.todos/backend/app/services/overpass-traag-uitwijken-of-melden.md`
  - `.todos/frontend/src/assistant-names-opruimen.md`
  - `.todos/frontend/src/components/play-area/adresresultaten-dubbel-en-lang.md`
  - `.todos/frontend/src/components/play-area/plekken-met-dezelfde-naam.md`
  - `.todos/.claude/skills/vue-shadcn/donker-thema-en-lettertypen-bijwerken.md`
- **Aangevuld:** `.todos/frontend/e2e-tests-met-playwright.md`.
- **Voor productie:** zet `APP_PASSWORD` in het GitHub-secret `APP_SECRETS` vóór de push naar `main`. Anders start de backend niet, want daar staat `DEBUG=false`.

## Commits op main

- De mergecommit van `sprint/1-basis-speelveld` (volgt bij het afsluiten).
- **Fundament:** `9e52421` auth, `52ef455` modellen/stubs, `61bda73` auth-frontend, `26d11ef` routes.
- **Tracks:** `3ccd893` merge A (`ba7a9e2`, `d5bba22`, `b9fe62f`), `113e2cf` merge C (`ef871ee`…`2e1bd40`), `b3924e6` merge B (`96f91a1`…`e82b998`).
- **Integratie:** `8a95876` time-outs, `7ad9036` flowtest. **Documentatie:** `c7290c5`…`5a6aa8b`.

## Cijfers

| | |
| :--- | :--- |
| Fases | 3 (2 sequentieel, 1 parallel) |
| Agents gestart | 6 (fundament, 3 tracks, integratie, documentatie) |
| Parallelle tracks | 3 |
| Mergeconflicten | 0 |
| Herstelrondes na falende controles | 0 door de leider. De integratie herstelde zelf één rode commit (`8a95876`, met `--amend`) |
| Handmatige ingrepen (leider / gebruiker) | 3 / 0. De leider besliste over de foutmeldingen (`detail` versus `messages`), stopte een testbackend die track B liet draaien en verwijderde de worktree die daardoor op slot stond |

## Evaluatie werkwijze

**Ging goed**

- **Fundament:** de vaste foutcodetabel, de fixtures per schermtoestand en de response-bouwers lieten drie tracks zonder één conflict naast elkaar bouwen. Track C bouwde helemaal zonder backend.
- **Eigendomscontrole:** `check_ownership.py` gaf per track direct uitsluitsel. Er waren geen schendingen.
- **Echte backend en browser** vonden wat de unittests misten:
  - een JSON-`null` in plaats van SQL `NULL` (fase 1);
  - de time-outketen bij Overpass en dubbele Nominatim-resultaten (fase 3).
- **Rapporten:** elke agent leverde een volledig rapport, met bruikbare tips voor de volgende fase.

**Ging minder**

- **Foutmeldingen:** volgens de foutcodetabel ging de `detail` naar de gebruiker, terwijl de bestaande `useApiError` dat bewust nooit doet. De leider moest dat tijdens de sprint beslissen.
- **Contrast:** de startkleuren uit het ontwerp halen in het donkere thema geen 4,5:1. Dat bleek pas in track B.
- **Skill buiten eigendom:** de skill `design-system` vraagt om bestanden bij te werken die niet van track B waren.
- **Achtergebleven proces:** track B liet een testbackend draaien, waardoor de worktree op slot bleef.
- **Rode commits:** twee tussencommits van het fundament waren niet groen. Een `| tail` verborg een falende testrun, wat een rode commit opleverde in de integratie.
- **Shell in de worktree:** `pytest` en `ruff` draaien vanaf de root van een worktree vroeg uitzoekwerk. De gelinkte `.venv` en `node_modules` verschijnen als untracked.
- **Geen browser in het project:** er is geen Playwright. Track B en de integratie installeerden zelf playwright-core, en track C keek niet in een browser.
- **Hulpartikelen:** Prettier en de frontmatter-parser van de hulpartikelen botsen bij lange `keywords`. Dat kwam pas bij de eindcontrole boven.

**Verbetervoorstellen**

1. **Prompt voor subagents:** voeg aan de vaste prompt in de skill `sprint-plan` (mode 4) twee regels toe:
   - "Stop elk proces dat je start voordat je rapporteert, en noem de PID's."
   - "Zet geen pipe achter een testcommando waarvan de uitkomst telt (of gebruik `set -o pipefail`)."

   *Waarom:* de achtergebleven backend van track B, en de rode commit `8a95876`. *Effect:* geen worktrees op slot en geen groen ogende falende runs. — **Status:** doorgevoerd (`48c1579`)
2. **Werken in een worktree:**
   - zet in de werkafspraken van het bouwplantemplate het commando `pytest --rootdir=backend -c backend/pyproject.toml` voor de root van een worktree;
   - zet in `.gitignore` `.venv` en `node_modules` zonder slash aan het eind, zodat ook de symlinks genegeerd worden.

   *Waarom:* track A verloor er tijd aan en kon de symlinks per ongeluk committen. *Effect:* minder uitzoekwerk en geen risico. — **Status:** doorgevoerd (`48c1579`)
3. **Mode 1 strenger:** laat de skill `sprint-plan` bij het voorbereiden drie dingen doen:
   - de foutcodetabel toetsen aan de bestaande foutweergave (`useApiError`/`messages`);
   - bij een uitstralingstrack het contrast van de startkleuren vooraf berekenen;
   - de bestanden die de skill `design-system` wijzigt in het eigendom van die track opnemen.

   *Waarom:* de drie besluiten die nu midden in de sprint vielen. *Effect:* minder besluiten midden in de sprint. — **Status:** doorgevoerd (`48c1579`)
4. **Elke commit groen:** laat de pre-commit-hook bij gewijzigde backendbestanden `pytest -x -q` draaien. *Waarom:* de rode tussencommits in fase 1 en 3. *Effect:* `git bisect` blijft bruikbaar en een rode commit valt direct op. Nadeel: een commit duurt een paar seconden langer. — **Status:** doorgevoerd (`48c1579`)
5. **Een regel over WebSockets:** zet in `.claude/rules/backend-rules.md` dat een eigen close-code (zoals 4401) pas na `accept()` de browser bereikt. *Waarom:* het fundament moest dit zelf uitzoeken. *Effect:* de volgende WebSocket met auth gaat meteen goed. — **Status:** doorgevoerd (`48c1579`)
6. **Prettier bij hulpartikelen:** laat de pre-commit-hook ook `prettier --check` draaien op `src/content/help`, of laat `lib/help/frontmatter.ts` lijsten over meerdere regels lezen. *Waarom:* de documentatie-agent zag de fout pas bij `npm run lint`. *Effect:* de fout komt al bij het committen boven. — **Status:** doorgevoerd (`48c1579`)
7. **E2E met Playwright** (todo `.todos/frontend/e2e-tests-met-playwright.md`), met `page.route`-mocks voor Overpass en Nominatim. *Waarom:* er ontbrak een browser, de browserrun was niet herhaalbaar en er gingen te veel echte verzoeken naar buiten. *Effect:* elke frontendtrack kan zijn schermen controleren. — **Status:** todo (bestaat al; te groot voor nu)
