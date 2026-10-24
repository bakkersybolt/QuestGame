# Sprint 1 – Basis en speelveld: bouwplan

Overdrachtsdocument voor de fases van sprint 1. De sprint wordt uitgevoerd door een leider-agent die de fases aan
subagents geeft (skill `sprint-plan`, mode 4). Start met: *"/sprint-plan uitvoeren sprint 1"*.

Plakken uit [`overzicht.md`](../overzicht.md): 1. Basis, 2. Speelveld tekenen, 3. Plekken in het speelveld.
Verslagen per fase en van de sprint staan in deze map (`verslag-fase-<n>-<titel>.md`, `verslag-sprint.md`).

## Doel van de sprint

Na deze sprint heeft de app een eigen uitstraling: nacht-rood-goud, met Cinzel en Nunito, standaard donker en met een
schakelaar naar licht. Hij heeft een bovenbalk met het beheermenu en staat achter één wachtwoord. De beheerder zoekt
zijn adres op, tekent de grens van het speelveld op de kaart, haalt plekken op uit OpenStreetMap en beheert die
plekken (aan/uit, hernoemen, eigen plekken toevoegen en verwijderen).

**Klaar als**: stroom A uit `.docs/ontwerp/02-gebruikers-en-stromen.md` werkt van begin tot eind in de app, achter het
wachtwoord, en daarmee is succescriterium 1 gehaald ("speelveld in minder dan 5 minuten, met OSM-plekken").
Zonder cookie geeft elke route onder `/api/v1`, behalve `/health` en `/auth/*`, een 401, en dat geldt ook voor de
WebSocket.

## Huidige situatie

Geverifieerd op `main` (`6df6cae`).

- **Backend:**
  - Er zijn alleen `health` en `devices` (`backend/app/api/v1/endpoints/devices.py`, inclusief de WebSocket
    `/devices/stream` en `contract_router`), geregistreerd in `backend/app/api/v1/router.py`.
  - Er is geen authenticatie en geen map `backend/app/services/`.
  - De tabellen komen er met `create_all` in de lifespan van `backend/app/main.py`; er is geen Alembic.
  - De configuratie staat in `backend/app/core/config.py` (`Settings`). `httpx` staat al in `requirements.txt`,
    `shapely` nog niet.
- **Tests:** `backend/tests/conftest.py` gebruikt SQLite in het geheugen, met `FakeIot`/`FakeBroker`. De fixture
  `client` overschrijft `get_db` en `get_iot`. Er zijn `test_contract.py` (contract firmware ↔ backend),
  `test_devices.py` en `test_docs.py` (de configuratie moet in `docs/configuratie.md` staan).
- **Frontend:**
  - `frontend/src/App.vue` bouwt de bovenbalk uit `meta.nav` in `frontend/src/router/routes.ts`.
  - `/` is nog de welkomstpagina van AppCreator (`frontend/src/views/HomeView.vue`).
  - `frontend/src/services/api.ts` heeft nog een JWT-interceptor uit de boilerplate (`localStorage.access_token`).
  - `frontend/src/composables/useDeviceStream.ts` verbindt elke 3 s opnieuw.
- **Uitstraling:**
  - De tokens zijn neutraal en licht, met Inter (`frontend/src/assets/brand/tokens.css`);
    `frontend/src/assets/index.css` koppelt `dark:` aan de klasse `.dark`.
  - `frontend/design-guard.json` verbiedt `dark:`; `.claude/rules/design-rules.md` staat nog op
    "nog niet vastgelegd" en schrijft één lettertype voor.
- **Hulp:** `frontend/src/content/help/` heeft de categorieën `aan-de-slag` en `apparaten`. De test
  `content/help/__tests__/docs.spec.ts` eist een `meta.help` met een bestaand artikel voor elke route.
- **Tools:** `tools/devtools.py` (`_request`, gebruikt door `provision_device.py`) roept de REST-API aan zonder
  inloggen.
- **Deploy:** geheimen gaan via het GitHub-secret `APP_SECRETS`; `deploy/app.env` zet `DEBUG=false`.
- **Ontbreekt:** inloggen, de modellen `play_areas`/`places`, alle `/play-area`-endpoints, een kaart (Leaflet staat
  niet in `package.json`), de uitstraling en het beheermenu, en e2e-tests (geen Playwright).
- **Todo's en open vragen:** de open vraag `.docs/open-vragen/knop-op-controller.md` en de todo
  `.todos/firmware/hardware-onderdelen-kiezen.md` horen bij sprint 3/4, niet bij deze sprint. Nieuw:
  `.todos/frontend/e2e-tests-met-playwright.md`.

## Gewenste situatie

- **Flow**: stroom A helemaal (stap 1–4 met de uitzonderingen). Stroom B en C komen niet in deze sprint.
- **Regels**:
  - **Toegang:** zie `.docs/ontwerp/05-api-en-toegang.md`. Is `APP_PASSWORD` leeg en staat `DEBUG` aan, dan staat
    de beveiliging uit. Is `APP_PASSWORD` leeg en staat `DEBUG` uit, dan start de backend niet.
  - **Speelveld:** er is er altijd precies één; de backend maakt het bij het opstarten aan als het ontbreekt, nog
    zonder grens.
  - **Grens opnieuw opslaan:** plekken buiten de nieuwe grens gaan uit (`enabled = false`). Plekken binnen de grens
    gaan niet vanzelf weer aan.
  - **Plekken ophalen:** opnieuw ophalen voegt alleen nieuwe plekken toe, herkend aan `osm_id` (uniek per
    speelveld).
  - **Eigen plekken:** een eigen plek kan verwijderd worden; een OSM-plek alleen uitgezet. Een plek moet binnen de
    grens liggen om toegevoegd of aangezet te worden.
- **Datamodel**:
  - `play_areas` en `places` volgens `.docs/ontwerp/04-datamodel.md`.
  - **Afwijking:** `play_areas.boundary` is nullable. `null` betekent "nog geen grens getekend"; het middelpunt
    staat dan op het standaardmiddelpunt.
- **UI**:
  - #1 Inloggen.
  - #5 Speelveld.
  - De bovenbalk met "Avontuur" en het tandwielmenu "Beheer" (Speelveld, Apparaten, Help en de themaschakelaar),
    die op een telefoon inklapt tot een hamburgermenu.
  - Een tijdelijk Avontuur-startscherm op `/`.
  - De bestaande schermen (#9 Apparaten, Help) in de nieuwe stijl via de tokens.

## Buiten scope

- Avontuur (#2) met hoofdstukken, Verhaal (#3, #4) en Instellingen (#8): sprint 2. Rondjes (#6, #7): sprint 3.
  Deze menu-items komen er pas als het scherm er is.
- E2E-tests in een browser (todo `.todos/frontend/e2e-tests-met-playwright.md`).
- Alembic: nog steeds `create_all`. Dat is genoeg, want de sprint maakt alleen nieuwe tabellen aan.
- Firmware en contract: geen wijzigingen. De controller merkt niets van het wachtwoord, want hij gebruikt MQTT.

## Werkafspraken (gelden voor elke fase)

- Lees eerst `CLAUDE.md` en `.claude/rules/*.md`. **Alle code in het Engels** (identifiers, enums, comments,
  commits); alleen teksten voor de gebruiker in het Nederlands. Geen `any`, geen suppressies zonder toelichting.
- Problemen buiten de scope gaan als todo in `.todos/` (skill `todo-beheer`). Onduidelijkheden die een besluit
  vragen gaan in `.docs/open-vragen/` (skill `open-vragen`).
- **Git:** de sprint draait op `sprint/1-basis-speelveld`, vanaf `main`. Parallelle tracks werken in een eigen
  worktree op `sprint-1/fase-<n>-<track>` en committen alleen daar. Alleen de leider merget. Pushen alleen
  na akkoord van de gebruiker, aan het eind van de sprint. Engelse conventional commits met de Co-Authored-By-regel.
- **Bestandseigendom:** een parallelle track wijzigt alleen de bestanden in zijn eigendomslijst. Modellen,
  migraties, `models/__init__.py`, `api/v1/router.py`, `api/deps.py`, `core/config.py`, `main.py`,
  `tests/conftest.py`, `tests/factories.py`, `frontend/package.json`, `frontend/src/router/*`,
  `frontend/src/services/api.ts`, `frontend/src/stores/auth.ts`, `content/help/categories.json` en `schema.d.ts`
  worden alleen in fundament- of integratiefases gewijzigd.
- Elke modelwijziging krijgt een migratie (Alembic, zodra die is ingericht; tot dan maakt `create_all` alleen nieuwe
  tabellen aan). Test een migratie eerst op een testdatabase (zie "Lokaal testen").
- Na schema- of routewijzigingen: types genereren (`cd frontend && npm run generate:types` met de backend op
  :8200, of `npx openapi-typescript http://localhost:<poort>/openapi.json --output src/types/schema.d.ts`).
- Controles: backend `.venv/bin/pytest` en `.venv/bin/ruff check .`; frontend `npm run lint`, `npm run build`
  en `npm run test`. Voeg geen nieuwe meldingen toe.
- **Shell in worktrees:** geen `cd x && y` of `cd x; y`, geen `git -C`, geen heredocs, geen shell-lussen (de hook
  `.claude/hooks/worktree-shell-guard.py` weigert die met uitleg). Eén frontend-testbestand:
  `npm --prefix frontend run test -- <bestand>`. Nooit twee pytest-runs tegelijk op dezelfde testdatabase.
- Schrijf tests bij wat je bouwt (skill `test-engineer`); een fase is pas klaar als de controles slagen.
- **Geen echte externe diensten in tests:** Nominatim en Overpass worden in de tests altijd gemockt (bijvoorbeeld
  met `httpx.MockTransport` of een fake-client via een dependency), zodat de tests niets naar buiten sturen.
- Documentatie (skill `documentatie`, "Tijdens een fase"): nieuwe route → `meta.help` en een conceptartikel in
  `frontend/src/content/help/`; nieuwe configuratievariabele → `docs/configuratie.md`; nieuw CLI-commando of
  beheertaak → `docs/beheer.md`. De rest schrijft de documentatie-agent bij het afsluiten van de sprint.
- Na elke fase schrijft de leider "Stand na fase N" in dit document en een faseverslag
  `verslag-fase-<n>-<titel>.md` in deze map.
- **Poorten:** deze app gebruikt Postgres **5434**, backend **8200**, frontend **5300**;
  testbackends van agents **8201–8209** (track A 8201, B 8202, C 8203), end-to-end
  op **8210/5310**. Raak poorten van andere apps nooit aan (zie `appcreator ports`).

### Lokaal testen zonder de database van de gebruiker te raken

De pytest-suite gebruikt SQLite in het geheugen en heeft geen database nodig. Een draaiende testbackend (types
genereren, met de hand proberen) wel:

1. Testdatabase: `docker exec questgame-postgres createdb -U postgres questgame_<naam>_test`
   (de naam moet "test" bevatten).
2. Testbackend: `DATABASE_URL=postgresql+asyncpg://postgres:postgrespassword@localhost:5434/questgame_<naam>_test MQTT_ENABLED=false .venv/bin/uvicorn app.main:app --port <8201+>`.
3. Ruim daarna op: testbackend stoppen, `docker exec questgame-postgres dropdb -U postgres questgame_<naam>_test`.

## Besluiten (afgestemd met de gebruiker)

- **Succeskleur**: `--brand-success` is goud, gelijk aan het accent. Jade blijft zo uniek voor `be_outside`. De regel
  "groen voor gelukt" in `design-rules.md` wordt "goud (`success`) voor gelukt".
- **Thema**: donker en licht, standaard donker, met een schakelaar in het beheermenu. De keuze wordt per browser
  onthouden (`useDark` uit `@vueuse/core`, of een eigen composable daarbovenop). De lichte modus gebruikt dezelfde
  `--brand-*`-namen. Beide thema's halen een contrast van minstens 4,5:1.
- **Vuurrood als vlak en als tekst** (open vraag beantwoord aan het eind van sprint 1, optie 2): in het donkere
  thema is `--brand-primary` een dieper rood `oklch(0.57 0.21 28)` met witte tekst erop. Rood als tekstkleur is
  het nieuwe token `--brand-primary-ink` (`text-primary-ink`; donker `oklch(0.7 0.19 32)`, licht gelijk aan
  primary). `text-primary` als tekstkleur is verboden in `design-guard.json`. Dit vervangt de tijdelijke keuze
  van track B in "Stand na fase 2". Zie `.docs/ontwerp/07-navigatie-en-uitstraling.md`.
- **Adres zoeken**: via de backend met het nieuwe endpoint `GET /play-area/geocode?q=` (Nominatim). Zo zet de
  backend een eigen `User-Agent`, houdt hij 1 verzoek per seconde aan en staat het endpoint achter het wachtwoord.
  Het endpoint slaat niets op en verplaatst alleen de kaart. Dit is een aanvulling op `05-api-en-toegang.md`.
- **OSM-plekken**: een vaste set soorten. `PlaceKind` is `playground`, `bench`, `square`, `park`, `pitch`,
  `picnic_table`, `fountain`, `tree` of `custom`. Bomen (`natural=tree`) komen alleen mee als ze een `name`
  hebben. Er komen hooguit 100 nieuwe plekken per keer bij. Een OSM-object zonder naam krijgt de Nederlandse naam
  van zijn soort ("Bankje", "Speeltuin").
- **Speelveld zonder grens** (afwijking van het datamodel): `boundary` is nullable. Bij het opstarten maakt de
  backend één speelveld aan als het er niet is: `name` "Speelveld", `boundary` `null` en het middelpunt uit de
  instellingen `DEFAULT_CENTER_LAT`/`DEFAULT_CENTER_LON` (standaard `52.1326`, `5.2913`, het midden van Nederland).
  Bij `PUT` wordt het middelpunt het zwaartepunt van de veelhoek.
- **Cookie**:
  - Naam `questgame_session`, waarde `<expiry-unix>.<hmac-sha256-hex>`. De sleutel is
    `sha256("questgame-session:" + APP_PASSWORD)`, dus er is geen extra geheim nodig, en een ander wachtwoord
    logt iedereen uit.
  - Instellingen: `httpOnly`, `SameSite=Lax`, `Secure` als `DEBUG` uit staat, `Max-Age` 30 dagen, `path=/`.
  - Wachtwoord en handtekening worden vergeleken met `hmac.compare_digest`.
- **Rem op inlogpogingen**: hooguit 10 mislukte pogingen per minuut, voor alle clients samen, in het geheugen. Na
  de tiende volgt 429. Een rem per IP werkt niet goed achter Traefik, en er is maar één gebruiker. (Herzien
  t.o.v. het voorstel "5 per minuut per IP".)
- **WebSocket**: `/devices/stream` controleert het cookie bij de handshake. Zonder geldig cookie sluit hij met
  code `4401`. `useDeviceStream` verbindt daarna niet opnieuw en stuurt naar `/inloggen`.
- **Startscherm**: `/` wordt tijdelijk een Avontuur-scherm in de nieuwe stijl ("Je avontuur begint binnenkort").
  Voor de beheerder staat er een link naar het Speelveld. In sprint 2 wordt het #2. `HomeView.vue` verdwijnt.
- **Beheermenu**: toont alleen schermen die al bestaan: Speelveld, Apparaten en Help, plus de themaschakelaar en
  "Uitloggen" (alleen als de beveiliging aan staat).
- **Kaart**: Leaflet met `@geoman-io/leaflet-geoman-free` voor het tekenen en wijzigen van de veelhoek, met
  OSM-tegels en bronvermelding. Een plek is een rond icoontje met een lucide-icoon per soort, in `primary` als hij
  aan staat en in `muted` als hij uit staat. Zo zijn er geen extra kleurtokens per soort nodig.
- **Geometrie**: de backend controleert de grens met `shapely`: een geldige GeoJSON-`Polygon` met één buitenring
  van minstens 3 verschillende punten, die zichzelf niet snijdt (`is_valid`), met coördinaten binnen WGS84 en een
  oppervlak van hooguit 25 km². "Binnen de grens" betekent `polygon.covers(point)`.
- **Tools**: `tools/devtools.py` logt in met `APP_PASSWORD` uit de omgeving of `backend/.env`, als dat is ingesteld,
  en stuurt het cookie mee.

## Stand na fase 1 (Fundament) – klaar

Sprintbranch op `26d11ef`; backend 107 tests, frontend 121 tests, lint/build/ruff groen.

- **Besluiten (leider, fase 1)**:
  - **Foutmeldingen in de frontend**: de regel van `useApiError` blijft: de frontend toont nooit de `detail` van de
    backend. Schermen geven per aanroep `messages` (status → tekst) mee met de Nederlandse teksten uit de
    foutcodetabel. Waar één status twee betekenissen heeft (409 bij ophalen vs. verwijderen, 422 bij aanzetten vs.
    naam), kiest de aanroep de juiste tekst; de naam wordt al in het formulier gecontroleerd.
  - **WebSocket**: `/devices/stream` accepteert eerst en sluit dan met 4401, want een weigering vóór `accept` komt
    in de browser aan als 1006. `require_auth` laat WebSocket-verbindingen door; het endpoint controleert zelf
    (`websocket_authenticated` in `api/deps.py`).
  - **Inlogrem**: na de 10e fout binnen een minuut wordt ook het goede wachtwoord geweigerd (429).
  - **Backend onbereikbaar bij `auth.check()`**: `checked` blijft `false`, de guard laat de navigatie door en
    vraagt het bij de volgende navigatie opnieuw.
- **Datamodel** (geen Alembic, `create_all`): `backend/app/models/play_area.py` met `PlayArea` (`play_areas`,
  `boundary` `JSON(none_as_null=True)` nullable) en `Place` (`places`, `UniqueConstraint`
  `uq_places_play_area_osm_id` op `(play_area_id, osm_id)`, FK `ondelete=CASCADE` + ORM-cascade, geen
  `passive_deletes`). Async lazy loading van `play_area.places` faalt: gebruik `selectinload`.
- **Backend**:
  - `core/config.py`: `APP_PASSWORD`, `DEFAULT_CENTER_LAT/LON`, `NOMINATIM_URL`, `OVERPASS_URL`, `OSM_USER_AGENT`,
    property `auth_enabled`.
  - `core/security.py`: `make_session_token`, `verify_session_token`, `check_password`, `LoginThrottle` +
    `login_throttle`, `SESSION_COOKIE`, `SESSION_MAX_AGE_S`.
  - `api/deps.py`: `require_auth`, `is_authenticated`, `websocket_authenticated`, `WS_UNAUTHORIZED = 4401`.
  - `services/play_area_setup.py`: `ensure_play_area(session)` en `check_auth_settings()`, in de lifespan van
    `main.py` (controle → `create_all` → speelveld).
  - `schemas/auth.py` (`LoginRequest`, `AuthStatus`) en `schemas/play_area.py` (alle schema's uit fase 1).
  - `endpoints/play_area.py`: zeven stubs (501) met `responses=`; de Nederlandse `detail`-teksten staan er als
    constanten (`NO_BOUNDARY`, `OUTSIDE_BOUNDARY`, …) voor track A.
  - `shapely>=2.0` (2.2.0) in `requirements.txt` en `.venv`.
  - `tools/devtools.py`: `app_password()` en `_session(api)`; notitie in `tools/README.md`, beheertaak in
    `docs/beheer.md`.
- **API**: `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` af; `require_auth` op `devices`,
  `contract_router` en `play_area`. `/play-area/*` geeft 501.
- **Tests**: `conftest.py` (autouse `auth_on`, `client` ingelogd, `anon_client`, `open_client`), `test_auth.py`
  (30), `test_contract_play_area.py` (17, eigendom track A), `test_play_area_setup.py` (4), `test_devtools.py`
  (4), `factories.py` (`make_play_area`, `make_place`, `square()`, `SQUARE_UTRECHT`, `SQUARE_CENTER`,
  `POINT_INSIDE/OUTSIDE`, `OVERPASS_SAMPLE`, `NOMINATIM_SAMPLE`).
- **Frontend**:
  - Afhankelijkheden: `leaflet`, `@types/leaflet`, `@geoman-io/leaflet-geoman-free`, `@fontsource-variable/cinzel`,
    `@fontsource-variable/nunito`. shadcn: `dropdown-menu`, `sheet`, `switch`, `dialog`, `alert-dialog`, `badge`,
    `skeleton`, `card`.
  - `stores/auth.ts` (`authenticated`, `authEnabled`, `checked`, `check`, `login`, `logout`, `markLoggedOut`,
    `apply`); `router/guard.ts` (`authGuard`, `goToLogin`), geregistreerd in `router/index.ts`.
  - `services/api.ts`: geen JWT meer, `withCredentials: true`, `setUnauthorizedHandler`/`notifyUnauthorized`
    (de 401-logica zit in `goToLogin`, zo is er geen importcyclus).
  - `useDeviceStream.ts`: 4401 → niet opnieuw verbinden, `notifyUnauthorized()`.
  - `routes.ts`: `meta.public`, `meta.navGroup`; routes `home` → `AdventureView`, `login` (`/inloggen`),
    `play-area` (`/speelveld`). Stubschermen `AdventureView.vue`, `LoginView.vue`,
    `views/play-area/PlayAreaView.vue`. `HomeView.vue` + spec staan nog (track B haalt ze weg).
  - Types: `schema.d.ts` gegenereerd; `types/playArea.ts`, `types/auth.ts` via `types/index.ts`.
  - Fixtures: `test/fixtures/playArea.ts` (`squareUtrecht`, `places`, `playAreaEmpty`, `playAreaBoundaryNoPlaces`,
    `playAreaWithPlaces`, `fetchOsmAdded`, `fetchOsmNone`, `geocodeResults`, `geocodeEmpty`) en
    `test/fixtures/auth.ts` (`authOn`, `authOff`, `loggedIn`); `test/helpers.ts`: `setAuthState()`, `mountView`
    zet standaard "ingelogd".
  - Hulp: categorie `speelveld`; concepten `aan-de-slag/inloggen.md`, `speelveld/speelveld.md`.
- **Todo's**: geen. **Open vragen**: geen.
- **Nog open**: alle `/play-area`-logica (→ track A), uitstraling/navigatie/inloggen (→ track B), scherm #5
  (→ track C).

## Stand na fase 2 (Uitstraling, speelveld-backend en -scherm) – klaar

Sprintbranch op `b3924e6` (merges `3ccd893` A, `113e2cf` C, `b3924e6` B); backend 220 tests, frontend 196 tests,
lint/build/ruff groen.

- **Besluiten (track B, tijdelijk; later beantwoord met optie 2, zie "Besluiten" bovenaan)**:
  in het donkere thema was `--brand-primary` `oklch(0.68 0.2 32)` met nachtblauwe tekst erop (`--brand-on-primary`), want wit op rood en rood als tekst halen niet allebei 4,5:1.
  Licht thema: wit op rood. `--brand-success` is goud in donker, donker goud `oklch(0.5 0.11 75)` in licht.
  → `.docs/open-vragen/tekstkleur-op-vuurrood-donker-thema.md`.
- **Backend (track A)**:
  - `services/geometry.py`: `to_shape`, `validate_boundary` (ValueError met Nederlandse reden; sluit een open
    ring), `area_m2`, `centroid` → `(lat, lon)`, `contains` (`covers`).
  - `services/geocoding.py`: `ExternalServiceError`, dependency `get_http_client`/`HttpClient` (ook voor Overpass;
    in tests overschreven), `RateLimiter` + `nominatim_limiter` (`reset()`), `search_address(q, http)`.
  - `services/osm_places.py`: `OsmPlace`, `DEFAULT_NAMES`, `TAG_KINDS`, `build_query`, `kind_for`,
    `parse_elements`, `fetch_places(boundary, http)` (POST, time-out 30 s).
  - `services/play_area.py`: fouten `NoBoundaryError`, `OutsideBoundaryError`, `PlaceNotFoundError`,
    `OsmPlaceNotDeletableError`; `sort_places`, `build_place_read(s)`, `build_play_area_read`; `get_play_area`,
    `update_play_area`, `add_custom_place`, `update_place`, `delete_place`, `merge_osm_places`,
    `fetch_osm_places(session, http)`.
  - `endpoints/play_area.py`: alle zeven endpoints af. 422 van PUT: `detail` "Controleer de invoer: <reden>".
- **API**: alle `/play-area`-endpoints volgens de foutcodetabel.
- **Frontend (track B)**:
  - `assets/brand/tokens.css` (`:root` licht, `.dark` donker; nieuw `--brand-highlight`, `--brand-on-error`,
    `--brand-element-fire/-ice/-nature` + `--brand-on-element-*`, `--brand-font-heading`), `index.css` (Cinzel,
    Nunito, klassen `text-highlight`, `bg-element-*`, `text-element-*-foreground`, `text-destructive-foreground`).
  - `index.html`: `class="dark"` + inline-script op `localStorage['questgame-theme']`. `composables/useTheme.ts`
    (`theme`, `isDark`, `toggle`) op `useStorage`.
  - `components/layout/AppHeader.vue`, `AdminMenu.vue`, `MobileMenu.vue`, `useNavigation.ts`; testids
    `nav-admin-menu`, `nav-theme-toggle`, `nav-logout`, `nav-mobile-menu`, `nav-brand`, `nav-<route>`,
    `nav-admin-<route>`, `nav-mobile-<route>`.
  - `views/LoginView.vue` (401/429 via `messages`, alleen interne `redirect`), `views/AdventureView.vue`
    (`adventure-play-area-link`). `HomeView.vue` + spec weg.
  - `design-guard.json`: `dark:`-regel eruit, regel tegen Tailwind-paletkleuren erin. `design-rules.md` ingevuld.
- **Frontend (track C)**:
  - `services/playArea.ts`, `lib/places.ts` (labels, iconen, `canDelete`, `placeCount`, `boundaryToLatLngs`,
    `latLngsToBoundary`, `sameBoundary`), `composables/usePlayArea.ts` (`PLAY_AREA_MESSAGES` per aanroep/status).
  - `components/play-area/PlayAreaMap.vue` (async geladen met `defineAsyncComponent`), `PlaceList.vue`,
    `AddressSearch.vue` (debounce 400 ms), `PlaceNameDialog.vue`, `AddPlaceDialog.vue`.
  - `views/play-area/PlayAreaView.vue`; extra testids `place-rename-<id>`, `place-delete-<id>`,
    `place-source-<id>`, `play-area-no-boundary`, `play-area-nothing-found`, `play-area-loading`,
    `play-area-load-error`, `play-area-retry`.
- **Gedrag per scherm (#5)**: "Plek toevoegen" en "Plekken ophalen" staan uit zonder opgeslagen grens. "Geen plekken
  gevonden" alleen bij `added === 0` en een lege lijst; anders een toast "Geen nieuwe plekken gevonden". Een nieuwe
  eigen plek komt achteraan tot opnieuw laden.
- **Todo's**: nieuw `.todos/backend/app/services/http-fout-en-client-naar-gedeelde-plek.md`,
  `.todos/frontend/src/assistant-names-opruimen.md`,
  `.todos/.claude/skills/vue-shadcn/donker-thema-en-lettertypen-bijwerken.md`.
- **Open vragen**: nieuw `.docs/open-vragen/tekstkleur-op-vuurrood-donker-thema.md` (blokkeert niet).
- **Nog open (→ fase 3)**:
  - `@fontsource-variable/inter` uit `frontend/package.json` halen.
  - Een eigen geval voor de paletregel in `design-guard.spec.ts`; de testnaam "dark variants" aanpassen.
  - Een gedeelde fixture `mock_http` in `backend/tests/conftest.py` (nu dubbel in drie testbestanden van track A).
  - Met de hand: tekenen met Geoman in een echte browser, #5 op 390/1280 px en in beide thema's.
  - De gekozen tokenwaarden in `.docs/ontwerp/07-navigatie-en-uitstraling.md` (bij het afsluiten).

## Stand na fase 3 (Integratie) – klaar

Sprintbranch op `25e07ee`; backend 221 tests, frontend 200 tests (3× achter elkaar groen), lint/build/ruff groen.

- **Besluiten (fase 3)**: time-out van Overpass 60 s in de backend (`osm_places.py`); de frontend wacht 75 s op
  fetch-osm en 20 s op geocode (`services/playArea.ts`). Overpass deed er in de praktijk 24–37 s over.
- **Backend**: `tests/conftest.py` heeft een gedeelde autouse-fixture `mock_http` (elke test is standaard offline);
  de teardown van `client` verwijdert alleen zijn eigen overrides. `tests/test_flow_play_area.py` doorloopt stroom A
  (stap 1–11).
- **Frontend**: `@fontsource-variable/inter` verwijderd. `AddressSearch.vue` gebruikt de index in de lijstsleutel
  (Nominatim geeft soms dubbele resultaten). Fixtures `geocodeResults` met echte waarden en `nameTooShortDetail`
  (Pydantic-422 als lijst; de melding komt onder het veld). `design-guard.spec.ts` heeft een eigen geval voor de
  paletregel.
- **Gecontroleerd tegen een echte backend**: de vijf aannames van track C kloppen; het middelpunt komt ongerond terug.
- **Stroom A in de browser** (headless Chrome, 8210/5310): inloggen → adres zoeken → grens tekenen met Geoman →
  opslaan → plekken ophalen (4) → aan/uit → eigen plek toevoegen en verwijderen → uitloggen (daarna 401). Kaart in
  het donkere thema leesbaar, menu's boven de kaart, geen horizontale overflow op 390/1280 px.
- **Tools**: `devtools` logt in met `APP_PASSWORD`; `simulate_device.py` komt tot `POST /devices` (503 zonder MQTT).
- **Documentatie**: `docs/beheer.md` sectie `APP_PASSWORD` (lokaal, `APP_SECRETS`, ander wachtwoord, productie zonder
  wachtwoord, inlogrem); `speelveld/speelveld.md` noemt de duur van het ophalen.
- **Todo's**: nieuw `.todos/backend/app/services/overpass-traag-uitwijken-of-melden.md`,
  `.todos/frontend/src/components/play-area/adresresultaten-dubbel-en-lang.md`,
  `.todos/frontend/src/components/play-area/plekken-met-dezelfde-naam.md`; aangevuld
  `.todos/frontend/e2e-tests-met-playwright.md`.
- **Open vragen**: geen nieuwe.
- **Nog open**: documentatieronde, `07-navigatie-en-uitstraling.md` bijwerken met de gekozen tokens, sprintverslag.

## Fase 1 – Fundament (sequentieel)

**Doel**: toegang, datamodel, schema's, endpointstubs, gedeelde frontend-infrastructuur en de uitgangspunten voor
de tracks liggen vast, en alle controles slagen.

### Backend

- **Config** (`backend/app/core/config.py`):
  - `APP_PASSWORD: str = ""`.
  - `DEFAULT_CENTER_LAT: float = 52.1326` en `DEFAULT_CENTER_LON: float = 5.2913`.
  - `NOMINATIM_URL = "https://nominatim.openstreetmap.org"` en
    `OVERPASS_URL = "https://overpass-api.de/api/interpreter"`.
  - `OSM_USER_AGENT = "QuestGame/0.1 (+https://aaronbakker.nl)"`.
  - Een property `auth_enabled` (`bool(APP_PASSWORD)`).
  - Alles in `docs/configuratie.md` (eis van `test_docs.py`), met `APP_PASSWORD` als geheim via `APP_SECRETS`.
- **Startcontrole**: in de lifespan van `main.py`, vóór `create_all`: `RuntimeError` met een duidelijke melding
  als `APP_PASSWORD` leeg is en `DEBUG` uit staat. Na `create_all` het speelveld aanmaken als het ontbreekt,
  via `ensure_play_area(session)` in `backend/app/services/play_area_setup.py` (eigendom fundament).
- **Auth**:
  - `backend/app/core/security.py`: `make_session_token`, `verify_session_token` en de inlogrem `LoginThrottle`.
  - `backend/app/api/v1/endpoints/auth.py`: `/auth/login`, `/auth/logout` en `/auth/me`, helemaal af in deze
    fase.
  - In `backend/app/api/deps.py`: de dependency `require_auth` (laat alles door als `auth_enabled` uit staat).
  - In `api/v1/router.py`: `require_auth` op elke router behalve `health` en `auth`, ook op `contract_router`.
  - De WebSocket: de cookiecontrole uit "Besluiten" in `devices.py`, bij de handshake (dit ene stuk van
    `devices.py` hoort bij het fundament).
- **Modellen** (`backend/app/models/play_area.py`, opgenomen in `models/__init__.py`):
  - `PlayArea` en `Place` volgens het datamodel, met `boundary` nullable.
  - Een unieke index op `(play_area_id, osm_id)` voor rijen waar `osm_id` gevuld is: een `UniqueConstraint`
    werkt, want NULL telt in Postgres en SQLite niet als dubbel.
  - Een cascade van `play_areas` naar `places`.
- **Schema's** (`backend/app/schemas/play_area.py`):
  - `PlaceKind` en `PlaceSource` (`osm`, `custom`) als `StrEnum`.
  - `GeoJsonPolygon` (`type: Literal["Polygon"]`, `coordinates: list[list[tuple[float, float]]]`, `[lon, lat]`
    volgens GeoJSON).
  - `PlayAreaRead`: `id`, `name`, `boundary: GeoJsonPolygon | None`, `center_lat`, `center_lon`,
    `places: list[PlaceRead]`.
  - `PlayAreaUpdate`: `name` (1–100), `boundary: GeoJsonPolygon` (verplicht).
  - `PlaceRead`: `id`, `name`, `kind`, `lat`, `lon`, `source`, `osm_id`, `enabled`.
  - `PlaceCreate`: `name` (1–100), `lat`, `lon`; `kind` en `source` worden altijd `custom`.
  - `PlaceUpdate`: `name` (1–100), `enabled`.
  - `FetchOsmResult`: `added: int` en `places: list[PlaceRead]`, de volledige nieuwe lijst.
  - `GeocodeResult`: `display_name`, `lat`, `lon`.
  - Auth: `LoginRequest` (`password`) en `AuthStatus` (`authenticated: bool`, `auth_enabled: bool`).
- **Stubs**: `backend/app/api/v1/endpoints/play_area.py` met alle zeven endpoints, met de juiste `response_model`,
  `status_code` en `responses=` uit de foutcodetabel. Elk geeft `501`. Geregistreerd met prefix `/play-area`.
- **`shapely`** in `backend/requirements.txt` en geïnstalleerd in `backend/.venv`.
- **Tests**:
  - In `backend/tests/conftest.py`: `client` is een ingelogde client (via de fixture zet `settings.APP_PASSWORD`
    een testwaarde, en `client` doet `POST /auth/login`). Daarnaast `anon_client` zonder cookie en
    `open_client` met de beveiliging uit (`APP_PASSWORD` leeg, `DEBUG` aan).
  - `test_auth.py`:
    - inloggen goed en fout, met de cookievlaggen;
    - een verlopen en een vervalst cookie, en uitloggen;
    - de rem (de 11e fout geeft 429);
    - `/auth/me` in alle drie de standen;
    - zonder cookie 401 op `/devices` en `/contract`, maar 200 op `/health`;
    - de WebSocket zonder cookie (sluit met 4401) en met cookie;
    - de startcontrole (geen wachtwoord met `DEBUG` uit).
  - `backend/tests/test_contract_play_area.py`: elk `/play-area`-endpoint geeft 501 en zonder cookie 401.
    Eigendom track A.
  - `backend/tests/factories.py`: `make_play_area(db, boundary=SQUARE_UTRECHT | None)`,
    `make_place(db, play_area, **overrides)`, de constanten `SQUARE_UTRECHT` (een vierkant van ±200 m) en
    `POINT_INSIDE`/`POINT_OUTSIDE`, en voorbeeldantwoorden van Overpass en Nominatim als dicts
    (`OVERPASS_SAMPLE` met een speeltuin, een bankje zonder naam, een boom met en een boom zonder naam en een
    plek buiten de grens; `NOMINATIM_SAMPLE`).
  - `test_devices.py` blijft groen met de ingelogde `client`.
- **Tools**: in `tools/devtools.py` logt `_request` eerst in als `APP_PASSWORD` gezet is. Dan wordt
  `backend/.env` ook gelezen; `read_env` leest nu alleen de root-`.env`. Het cookie gaat mee via een
  `httpx.Client`. Daarna een korte notitie in `tools/README.md`.

### Frontend

- **Afhankelijkheden** (`package.json`): `leaflet`, `@types/leaflet`, `@geoman-io/leaflet-geoman-free`,
  `@fontsource-variable/cinzel` en `@fontsource-variable/nunito`. Inter blijft tot track B hem weghaalt.
- **shadcn-componenten** die de tracks nodig hebben, vooraf geïnstalleerd met `frontend/scripts/shadcn-add.sh`,
  zodat geen track `components/ui/` wijzigt: `dropdown-menu`, `sheet`, `switch`, `dialog`, `alert-dialog`,
  `badge`, `skeleton` en `card` (de componenten die er al zijn, worden overgeslagen).
- **`stores/auth.ts`** (Pinia):
  - de state `authenticated` en `authEnabled`, plus `checked`;
  - `check()` (`GET /auth/me`, één keer per sessie), `login(password)` en `logout()`.
- **`router/index.ts`**: een `beforeEach`-guard. Wacht op `auth.check()`. Is de route niet `meta.public`, staat de
  beveiliging aan en is de gebruiker niet ingelogd, dan naar `{ name: 'login', query: { redirect } }`. Staat de
  beveiliging uit, dan stuurt `/inloggen` door naar `home`.
- **`services/api.ts`**: de JWT-interceptor gaat eruit en `withCredentials` blijft standaard (zelfde origin). Bij
  een 401 op iets anders dan `/auth/login`: `auth.authenticated = false` en de router naar `login` met
  `redirect`.
- **`composables/useDeviceStream.ts`**: bij close-code `4401` niet opnieuw verbinden, maar
  `auth.authenticated = false` en naar `login`. Met een test.
- **`router/routes.ts`**: `RouteMeta` uitbreiden met `public?: boolean` en `navGroup?: 'player' | 'admin'`
  (`nav` blijft het label). De routes:
  - `/` `home` → `views/AdventureView.vue` (`nav: 'Avontuur'`, `navGroup: 'player'`,
    `help: 'aan-de-slag/welkom'`);
  - `/inloggen` `login` → `views/LoginView.vue` (`public: true`, `help: 'aan-de-slag/inloggen'`);
  - `/speelveld` `play-area` → `views/play-area/PlayAreaView.vue` (`nav: 'Speelveld'`, `navGroup: 'admin'`,
    `help: 'speelveld/speelveld'`);
  - `devices` krijgt `navGroup: 'admin'`;
  - `help` krijgt `nav: 'Help'` en `navGroup: 'admin'`.
- **Stubschermen**: `AdventureView.vue`, `LoginView.vue` en `views/play-area/PlayAreaView.vue`, elk met één kop,
  zodat de routes werken. `App.vue` blijft voorlopig zoals hij is, maar filtert alleen op `meta.nav`.
- **Hulp**: de categorie `speelveld` in `categories.json`, en de conceptartikelen `aan-de-slag/inloggen.md` en
  `speelveld/speelveld.md`.
- **Types**: `npm run generate:types` tegen een testbackend; daarna in `types/index.ts` export `PlayArea`,
  `Place`, `PlaceKind`, `PlaceUpdate`, `PlaceCreate`, `FetchOsmResult`, `GeocodeResult` en `AuthStatus`.
- **Fixtures per schermtoestand** (`frontend/src/test/fixtures/playArea.ts`, getypt met `schema.d.ts`):
  - `playAreaEmpty`: `boundary: null`, geen plekken, middelpunt Nederland ("Teken eerst je speelveld");
  - `playAreaWithPlaces`: het vierkant en vijf plekken (twee OSM aan, één OSM uit, twee eigen), gesorteerd
    volgens de weergaveregels;
  - `playAreaBoundaryNoPlaces`: met grens, zonder plekken;
  - `fetchOsmAdded`: `added: 3`;
  - `fetchOsmNone`: `added: 0` ("Geen plekken gevonden; voeg zelf plekken toe");
  - `geocodeResults`: drie resultaten, en `geocodeEmpty`.
- **Fixtures auth**: `frontend/src/test/fixtures/auth.ts` met `authOn`, `authOff` en `loggedIn`. Plus een helper in
  `test/helpers.ts` die de auth-store in tests op "ingelogd" zet, zodat `mountView` voor de bestaande schermen
  blijft werken.
- **Tests**: de guard (doorsturen met `redirect`, `/inloggen` overslaan als de beveiliging uit staat), de
  401-interceptor en de store.

### Foutcodetabel

Dit is de enige bron voor statuscodes, ook voor tests en e2e. De `detail`-teksten zijn Nederlands en gaan zo naar de
gebruiker.

Voor alle routes geldt: elke route behalve `/health` en `/auth/*` geeft **401** "Log opnieuw in" als er geen of
een ongeldig cookie is (alleen als de beveiliging aan staat).

#### Auth

| Endpoint | Succes | Fout → status, `detail` |
| :--- | :--- | :--- |
| `POST /auth/login` | 204 + cookie (ook als de beveiliging uit staat, dan zonder cookie) | Fout wachtwoord → **401** "Wachtwoord onjuist"; rem bereikt → **429** "Te veel pogingen, wacht een minuut"; veld ontbreekt → **422** |
| `POST /auth/logout` | 204, het cookie gewist | – |
| `GET /auth/me` | 200 `AuthStatus` | nooit 401 |

#### Speelveld

| Endpoint | Succes | Fout → status, `detail` |
| :--- | :--- | :--- |
| `GET /play-area` | 200 `PlayAreaRead` | – |
| `PUT /play-area` | 200 `PlayAreaRead` | Ongeldige veelhoek, te groot of naam leeg/te lang → **422** "Controleer de invoer" (met de reden in `detail`) |
| `GET /play-area/geocode?q=` | 200 `list[GeocodeResult]` (hooguit 5, mag leeg zijn) | `q` korter dan 3 tekens → **422**; Nominatim faalt of time-out → **502** "Het adres kon niet worden gezocht, probeer het later opnieuw" |
| `POST /play-area/places/fetch-osm` | 200 `FetchOsmResult` | Nog geen grens → **409** "Teken eerst je speelveld"; Overpass faalt of time-out → **502** "De plekken konden niet worden opgehaald, probeer het later opnieuw" |
| `POST /play-area/places` | 201 `PlaceRead` | Nog geen grens → **409** "Teken eerst je speelveld"; buiten de grens → **422** "Deze plek ligt buiten het speelveld"; naam leeg/te lang → **422** |
| `PATCH /play-area/places/{id}` | 200 `PlaceRead` | Bestaat niet → **404** "Niet gevonden"; `name` of `enabled` is `null`, of de naam is leeg → **422**; aanzetten buiten de grens → **422** "Deze plek ligt buiten het speelveld" |
| `DELETE /play-area/places/{id}` | 204 | Bestaat niet → **404** "Niet gevonden"; OSM-plek → **409** "Een plek uit OpenStreetMap kun je alleen uitzetten" |

### Uitgangspunten voor de tracks

- **PATCH-semantiek** (`PlaceUpdate`): beide velden zijn optioneel. Een weggelaten veld blijft ongewijzigd
  (`model_dump(exclude_unset=True)`). Een expliciete `null` geeft 422, want geen van beide velden kan gewist
  worden.
- **Gedeelde response-bouwers**: `build_play_area_read(play_area) -> PlayAreaRead` en
  `build_place_read(place) -> PlaceRead`. Ze komen in `backend/app/services/play_area.py`, staan op naam van
  track A en worden gebruikt door alle `/play-area`-endpoints. De stubs bouwen nog niets.
- **Gedeelde weergaveregels**:
  - De backend sorteert de plekken in elk antwoord: eerst `enabled` (aan vóór uit), dan op `name` zonder
    hoofdlettergevoeligheid, dan op `id`. De frontend toont ze in die volgorde en sorteert niet zelf.
  - Coördinaten worden niet afgerond.
  - De Nederlandse labels van `PlaceKind` staan alleen in de frontend (`frontend/src/lib/places.ts`, track C):
    `playground` "Speeltuin", `bench` "Bankje", `square` "Plein", `park` "Park", `pitch` "Sportveld",
    `picnic_table` "Picknicktafel", `fountain` "Fontein", `tree` "Boom", `custom` "Eigen plek". De backend
    gebruikt dezelfde teksten alleen als standaardnaam van een OSM-plek zonder naam (track A, een eigen
    constante).
- **Realtime per stap**: geen. #5 werkt zonder WebSocket; na elke actie past het scherm zijn eigen state aan met het
  antwoord.
- **Navigatie per scherm** (`07-navigatie-en-uitstraling.md`):
  - De routes en `meta.nav`/`navGroup` doet het fundament (`routes.ts`).
  - De bovenbalk, het tandwielmenu "Beheer", het hamburgermenu en de themaschakelaar doet track B
    (`App.vue`, `components/layout/*`).
  - De link van het Avontuur-startscherm naar `/speelveld` doet track B.
  - "Inloggen" verschijnt niet in de navigatie.
- **Gedeelde testhulpen**: backendscenario's in `backend/tests/factories.py` (nooit importeren uit een ander
  testbestand). Frontendmocks via `frontend/src/test/api.ts` en de fixtures uit `frontend/src/test/fixtures/`.
- **Guard-tests**: de stijlbewaking `design-guard.json` / `design-guard.spec.ts` bestaat al. Track B past de regels
  aan (de `dark:`-regel eruit). De tracks A en C hebben geen eigen uitzonderingen nodig. Een nieuwe guard is niet
  nodig.
- **Toestanden van #5 voor screenshots**: leeg (`playAreaEmpty`), grens zonder plekken
  (`playAreaBoundaryNoPlaces`), grens met plekken (`playAreaWithPlaces`) en na "Geen plekken gevonden"
  (`fetchOsmNone`).
- **Te beslissen**: niets.

## Fase 2 – Uitstraling, speelveld-backend en -scherm (parallel)

**Doel**: drie tracks bouwen tegelijk de backendlogica van het speelveld, de uitstraling met navigatie en inloggen,
en scherm #5. Daarna werkt elke track op zichzelf, met groene tests.

<!-- Eigendom is machineleesbaar voor `.claude/skills/sprint-plan/check_ownership.py`. -->

### Track A – Backend speelveld

- Eigendom: `backend/app/services/play_area.py`, `backend/app/services/geometry.py`,
  `backend/app/services/geocoding.py`, `backend/app/services/osm_places.py`,
  `backend/app/api/v1/endpoints/play_area.py`, `backend/tests/test_contract_play_area.py`,
  `backend/tests/test_play_area.py`, `backend/tests/test_places.py`, `backend/tests/test_geometry.py`,
  `backend/tests/test_geocoding.py`, `backend/tests/test_osm_places.py`
- **`geometry.py`**:
  - `to_shape(boundary)` en `validate_boundary(boundary)`: een `ValueError` met een Nederlandse reden, die het
    endpoint omzet naar 422.
  - `centroid(boundary)` en `contains(boundary, lat, lon)`.
  - Het oppervlak berekenen in m² met een eenvoudige lokale projectie; geen `pyproj`.
- **`play_area.py`**:
  - `get_play_area`, `update_play_area` (zet plekken buiten de grens uit), `add_custom_place`, `update_place`,
    `delete_place` en `merge_osm_places` (dubbelen op `osm_id` overslaan, hooguit 100 nieuwe, plekken buiten de
    grens overslaan).
  - Plus de response-bouwers uit het fundament.
- **`geocoding.py`**:
  - `search_address(q)` via `httpx.AsyncClient` naar `NOMINATIM_URL/search`, met `format=jsonv2`, `limit=5`,
    `accept-language=nl`, de `User-Agent` uit de instellingen en een time-out van 10 s.
  - Hooguit 1 verzoek per seconde met een `asyncio.Lock` en de tijd van de vorige aanroep.
  - Een fout geeft `ExternalServiceError`, wat 502 wordt.
- **`osm_places.py`**:
  - `fetch_places(boundary)` met een Overpass-query met een `poly:`-filter op de grens, voor de tags uit
    "Besluiten" (`leisure=playground|park|pitch`, `amenity=bench|fountain`, `leisure=picnic_table` of
    `tourism=picnic_site`, `place=square`, `natural=tree` met `name`).
  - `out center;` voor ways en relations. De tags worden omgezet naar `PlaceKind`; de `osm_id` is
    `"<type>/<id>"`.
- **Endpoints** dun volgens `backend-rules.md`; de 501-verwachtingen in `test_contract_play_area.py` vervangen.
- **Tests**:
  - alle regels en elke rij uit de foutcodetabel;
  - Nominatim en Overpass gemockt met de samples uit `factories.py`;
  - grens opnieuw opslaan zet plekken buiten de grens uit;
  - opnieuw ophalen maakt geen dubbelen;
  - de grens van 100 nieuwe plekken.

### Track B – Uitstraling, navigatie en inloggen

- Eigendom: `frontend/src/assets/brand/tokens.css`, `frontend/src/assets/index.css`, `frontend/index.html`,
  `frontend/design-guard.json`, `.claude/rules/design-rules.md`, `frontend/src/App.vue`,
  `frontend/src/components/layout/*`, `frontend/src/components/common/*`, `frontend/src/composables/useTheme.ts`
  (+ spec), `frontend/src/views/LoginView.vue`, `frontend/src/views/AdventureView.vue`,
  `frontend/src/views/HomeView.vue`, `frontend/src/views/__tests__/HomeView.spec.ts`,
  `frontend/src/views/__tests__/LoginView.spec.ts`, `frontend/src/views/__tests__/AdventureView.spec.ts`,
  `frontend/src/design/*`, `frontend/src/content/help/aan-de-slag/*`
- Mist er toch een shadcn-component, stop dan en meld het: `components/ui/` is van het fundament.
- Volg de skill `design-system`, modus "Uitstraling vastleggen", met de startwaarden uit
  `07-navigatie-en-uitstraling.md`.
- **Tokens voor donker en licht**:
  - De tokens staan in `:root` (licht) en `.dark`.
  - De nieuwe tokens `--brand-element-fire`/`-ice`/`-nature`, gekoppeld in `index.css` (bijv.
    `bg-element-fire`).
  - `--brand-success` is goud.
  - Het contrast wordt gecontroleerd op minstens 4,5:1, met de resultaten in het rapport.
- **Lettertypen**: Cinzel voor `--font-heading` (koppen, grote knoppen) en Nunito voor `--brand-font-sans`; de
  Inter-import gaat eruit.
- **Donker thema**: volg de stappen onder "Donker thema gekozen?" in de skill. Er komt een klein inline-script in
  `index.html` dat de klasse `dark` vóór de eerste render zet, zodat het scherm niet wit flitst.
  `useTheme.ts` biedt `isDark` en `toggle()`.
- **`App.vue` en `components/layout/`**:
  - De bovenbalk met het merk (Cinzel) en de `player`-routes als links.
  - Rechts een tandwiel "Beheer" (een `DropdownMenu` uit het fundament) met de `admin`-routes, de
    themaschakelaar ("Licht thema"/"Donker thema") en "Uitloggen" (alleen als `authEnabled`).
  - Onder 768 px een hamburgermenu (bijv. `Sheet`) met alles.
  - Op `/inloggen` geen navigatie.
  - Testids: `nav-admin-menu`, `nav-theme-toggle` en `nav-logout`.
- **#1 `LoginView.vue`**:
  - Een wachtwoordveld met vee-validate + Zod, `useFormFeedback` en `FormAlert`.
  - Bij 401 "Wachtwoord onjuist" en bij 429 de tekst uit de tabel.
  - Na inloggen naar `redirect` of `home`.
- **`AdventureView.vue`**: het tijdelijke startscherm (Cinzel-kop, een kaart in Ninjago-sfeer, "Je avontuur begint
  binnenkort", een link "Speelveld instellen" naar `play-area`). Haal `HomeView.vue` en zijn spec weg.
- **`src/design/`**: het voorbeeldscherm in de nieuwe stijl, in beide thema's.
- **Hulp**: `aan-de-slag/inloggen.md` en `aan-de-slag/welkom.md` bijwerken.
- **Tests**: LoginView (goed, fout, 429, redirect), het menu (de admin-items, uitloggen verborgen als de
  beveiliging uit staat, de themaschakelaar) en `useTheme`.
- Bekijk de schermen op 390 en 1280 px, in beide thema's, en noem het in het rapport.

### Track C – Scherm #5 Speelveld

- Eigendom: `frontend/src/views/play-area/*`, `frontend/src/components/play-area/*`,
  `frontend/src/services/playArea.ts` (+ spec), `frontend/src/composables/usePlayArea.ts` (+ spec),
  `frontend/src/lib/places.ts` (+ spec), `frontend/src/test/fixtures/playArea.ts`,
  `frontend/src/content/help/speelveld/*`
- **`services/playArea.ts`**: getypte functies voor alle zeven endpoints (types uit `@/types`).
- **`composables/usePlayArea.ts`**: de state van het scherm (laden, fout, het speelveld, acties); werkt de lijst
  bij met het antwoord van elke actie.
- **`lib/places.ts`**: de labels en lucide-iconen per `PlaceKind`.
- **`components/play-area/PlayAreaMap.vue`**:
  - Leaflet met OSM-tegels en bronvermelding (`import 'leaflet/dist/leaflet.css'`).
  - Geoman om de veelhoek te tekenen en te wijzigen, met `emit('boundary-change', polygon)`.
  - Markers als `divIcon` met thema-klassen (geen hex), en een klik op de kaart in de modus "plek toevoegen"
    (`emit('map-click', {lat, lon})`).
  - Alle Leaflet-code zit in dit component, zodat de tests het kunnen vervangen door een stub.
- **`PlaceList.vue`**: soort, bron (badge "OSM"/"Eigen"), een `Switch` aan/uit, hernoemen inline of in een
  dialoog, en verwijderen (alleen bij eigen plekken, met bevestiging).
- **`AddressSearch.vue`**: een zoekveld (debounce, minstens 3 tekens) met resultaten; een keuze centreert de kaart.
- **`AddPlaceDialog.vue`**: een naam voor een eigen plek na een klik op de kaart.
- **`views/play-area/PlayAreaView.vue`**:
  - Compact (een beheerscherm): de kaart met de lijst ernaast vanaf 1024 px, eronder op een telefoon.
  - Knoppen: "Opslaan" (alleen bij een gewijzigde grens), "Plekken ophalen uit OpenStreetMap" (uit zonder grens)
    en "Plek toevoegen".
  - Toestanden: een skelet, een fout met "Opnieuw", "Teken eerst je speelveld", "Geen plekken gevonden; voeg zelf
    plekken toe", en een toast "N plekken toegevoegd".
  - Testids: `play-area-save`, `play-area-fetch-osm`, `play-area-add-place`, `place-row-<id>` en
    `place-toggle-<id>`.
- **Fouten**: alle meldingen uit de foutcodetabel (`detail` van de API via `useApiError`).
- **Tests**: de view met `PlayAreaMap` als stub, in alle toestanden uit de fixtures; de composable; `places.ts`.
  Bouw tegen de fixtures; de backend van track A is nog niet beschikbaar.
- **Hulp**: `speelveld/speelveld.md` uitschrijven (een grens tekenen, plekken ophalen, uitzetten, eigen plekken).
- Gebruik alleen de bestaande thema-klassen (`bg-primary`, `text-muted-foreground`, …); de nieuwe tokens van track
  B komen pas bij de integratie.

## Fase 3 – Integratie (sequentieel)

**Doel**: tracks samenvoegen, routes en navigatie koppelen, types genereren en de stromen end-to-end testen.

- Merge in volgorde: A (`pytest` + `ruff`), daarna B en C (`npm run lint && npm run build && npm run test`).
- `npm run generate:types` opnieuw. Vergelijk de fixtures in `frontend/src/test/fixtures/playArea.ts` met echte
  antwoorden van een testbackend en pas ze aan als ze afwijken.
- **Backend-flowtest** `backend/tests/test_flow_play_area.py`:
  1. inloggen;
  2. `GET /play-area` geeft geen grens;
  3. de grens opslaan;
  4. plekken ophalen (Overpass gemockt);
  5. nogmaals ophalen geeft `added: 0`;
  6. een eigen plek toevoegen;
  7. een OSM-plek uitzetten en hernoemen;
  8. een eigen plek verwijderen;
  9. de grens kleiner maken, waarna de plekken buiten de grens uit zijn;
  10. een OSM-plek verwijderen faalt volgens de foutcodetabel;
  11. uitloggen, waarna `GET /play-area` faalt volgens de foutcodetabel.
- **Stroom A met de hand** (de leider, met een testbackend en `npm run dev` met `VITE_PROXY_TARGET`):
  - inloggen met een testwachtwoord, adres zoeken, een grens tekenen, opslaan, plekken ophalen;
  - het menu op 390 px (hamburger) en 1280 px, en beide thema's;
  - de Leaflet-kaart in het donkere thema (tegels licht, bediening leesbaar).
- **Documentatie**: `docs/configuratie.md` (nieuwe variabelen) en `docs/beheer.md` (`APP_PASSWORD` instellen in
  `APP_SECRETS`, wat er gebeurt bij een ander wachtwoord). Verder de hulpartikelen, met de categorie `speelveld`.
- **Voor de gebruiker**: zet vóór de push naar `main` `APP_PASSWORD` in het GitHub-secret `APP_SECRETS`.
  Anders start de backend in productie niet (`DEBUG=false`). Dit komt in het sprintverslag en in de
  afsluitvraag.
- Geen firmwarewijziging, dus geen hardwarechecklist. Wel: `tools/simulate_device.py` en
  `tools/provision_device.py` werken nog als `APP_PASSWORD` lokaal gezet is (met de hand of in een test van
  `devtools`).
