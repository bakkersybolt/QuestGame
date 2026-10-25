# Sprint 2 – Speelveld-kaart: bouwplan

Overdrachtsdocument voor de fases van sprint 2. De sprint wordt uitgevoerd door een leider-agent die de fases aan
subagents geeft (skill `sprint-plan`, mode 4). Start met: *"/sprint-plan uitvoeren sprint 2"*.

Plakken uit [`overzicht.md`](../overzicht.md):
- 4. Grenzen en basis
- 5. OSM-laag en aanpasbare doelen
- 6. Erf intekenen
- 7. Game-map

Verslagen per fase en van de sprint staan in deze map (`verslag-fase-<n>-<titel>.md`, `verslag-sprint.md`).

## Doel van de sprint

Na deze sprint maakt de beheerder op `/speelveld` in vier stappen een game-map op de manier van de brainstorm
(`.docs/game-design/brainstorm/map-creator/`):

1. **Grenzen:** adres (PDOK), basis, de veelhoek als harde spelgrens en een cirkel met waarschuwingsmarge als meetgrens.
2. **Erf:** onderdelen uit een vast palet op de PDOK-luchtfoto zetten en vrij verschuiven.
3. **Doelen:** een voorstel uit OpenStreetMap dat hij volledig kan aanpassen.
4. **Kaart:** de schetskaart met legenda en doelenlijst, en `playfield.json`.

**Klaar als**:
- Stroom A uit `.docs/ontwerp/02-gebruikers-en-stromen.md` (stap 1, 2, 4 en 5; de AI-scan en eigen luchtfoto zijn
  sprint 3) werkt van begin tot eind in de app.
- Voor Meenscharweg 39 (fixtures uit de brainstorm) geeft de app dezelfde 10 doelen, met afstand (±0,5 m) en richting,
  als de `playfield.json` van het prototype.
- De kaartstap toont een kaart die inhoudelijk gelijk is aan `speelveld/map.html` uit de brainstorm.

## Huidige situatie

Geverifieerd op `main` (`1b5f926`). Zie ook "Stand na fase 3" in
[`sprint-1-basis-speelveld/bouwplan.md`](../sprint-1-basis-speelveld/bouwplan.md).

- **Brainstorm** (`.docs/game-design/brainstorm/map-creator/`):
  - `make_map.py` is de referentie voor het gedrag (stdlib, één bestand, 752 regels).
  - `speelveld/osm_raw.json` en `erf.geojson` zijn de fixtures. `erf.geojson` is overgetrokken van Google: het mag
    alleen een testfixture zijn.
  - `playfield.json`, `map.svg` en `map.html` zijn de verwachte uitvoer.
  - `claude_code_prompt_speelveld.md` beschrijft de eisen; die gaat uit van een "basisstation", maar hier is het de
    FastAPI-backend.
  - `make_map_v1.py` en `erf_controle.png` negeren.
- **Backend:**
  - Model `backend/app/models/play_area.py`: `PlayArea` (`boundary` JSON, nullable, `center_lat`/`center_lon`) en
    `Place` (`UniqueConstraint uq_places_play_area_osm_id`).
  - Schema's in `backend/app/schemas/play_area.py`: `PlaceKind` (9 waarden), `GeoJsonPolygon`, `PlayAreaRead`,
    `PlayAreaUpdate`, `PlaceCreate`/`PlaceUpdate`, `FetchOsmResult`, `GeocodeResult`.
  - Endpoints in `backend/app/api/v1/endpoints/play_area.py`: 7 routes, met de foutteksten als constanten.
  - Services:
    - `geometry.py`: `validate_boundary`, `centroid`, `contains`, `area_m2`
    - `geocoding.py`: Nominatim, plus `HttpClient`, `get_http_client`, `RateLimiter` en `ExternalServiceError`
    - `osm_places.py`: Overpass met `poly:` en `out center`
    - `play_area.py`: `get_play_area`, `update_play_area`, `merge_osm_places` (max 100), `build_*`
    - `play_area_setup.py`
  - Tabellen komen er met `create_all` in de lifespan van `backend/app/main.py`. Er is **geen Alembic-map**, alleen
    de dependency in `requirements.txt`.
- **Tests:**
  - `backend/tests/conftest.py`: SQLite in het geheugen; autouse `mock_http` (elk verzoek zonder handler laat de test
    falen) en `auth_on`.
  - `factories.py`: `SQUARE_UTRECHT`, `make_play_area`, `make_place`, `OVERPASS_SAMPLE`, `NOMINATIM_SAMPLE`.
  - Speelveldtests: `test_play_area.py`, `test_places.py`, `test_geocoding.py`, `test_osm_places.py`,
    `test_geometry.py`, `test_contract_play_area.py`, `test_flow_play_area.py`.
- **Frontend:**
  - `views/play-area/PlayAreaView.vue` (`draftBoundary`, Leaflet async geladen).
  - `components/play-area/`:
    - `PlayAreaMap.vue`: Leaflet + Geoman; alleen veelhoek tekenen en bewerken.
    - `PlaceList.vue`, `AddressSearch.vue`, `PlaceNameDialog.vue`, `AddPlaceDialog.vue`.
  - `composables/usePlayArea.ts`: `PLAY_AREA_MESSAGES`, status → tekst. De backend-`detail` wordt nooit getoond.
  - `services/playArea.ts`: dunne axios-functies, `FETCH_OSM_TIMEOUT_MS = 75_000`.
  - `lib/places.ts`: soortlabels, iconen en de omzetting `[lon,lat]` ↔ `[lat,lng]`.
  - Fixtures: `test/fixtures/playArea.ts`.
  - Hulp: `content/help/speelveld/{speelveld,plekken-ophalen,eigen-plekken}.md`.
  - Geen Playwright.
- **Externe diensten** (gecontroleerd op 25-10-2026, alle drie 200):
  - PDOK Locatieserver `https://api.pdok.nl/bzk/locatieserver/search/v3_1/free?q=…&fq=type:adres`
  - PDOK-luchtfoto WMTS
    `https://service.pdok.nl/hwh/luchtfotorgb/wmts/v1_0/Actueel_orthoHR/EPSG:3857/{z}/{x}/{y}.jpeg`
    (zoom 0–19 in de capabilities)
  - WMS `https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0` (laag `Actueel_orthoHR`, voor sprint 3)
- **Ontbreekt:**
  - cirkel en basis
  - OSM-laag (gebouwen, wegen en dergelijke) en basisgebouw
  - erf-onderdelen
  - afstand en richting per doel
  - aanpasbare OSM-doelen (verslepen, soort, verwijderen)
  - SVG-kaart en `playfield.json`
  - PDOK
  - Alembic
- **Todo's die deze sprint oplost of raakt:**
  - `.todos/backend/app/services/http-fout-en-client-naar-gedeelde-plek.md`: fase 1.
  - `.todos/backend/app/services/overpass-traag-uitwijken-of-melden.md`: track A, reserveserver.
  - `.todos/frontend/src/components/play-area/adresresultaten-dubbel-en-lang.md`: track B, PDOK.
  - `.todos/frontend/src/components/play-area/plekken-met-dezelfde-naam.md`: track D, nummers, afstand en richting.
  - `.todos/frontend/e2e-tests-met-playwright.md`: fase 1 en 3.

## Gewenste situatie

- **Flow:** stroom A (nieuwe versie) in `02-gebruikers-en-stromen.md`, zonder de delen met "(sprint 3)".
- **Datamodel:** `04-datamodel.md`, met `play_areas` (nieuwe velden), `places` (`user_edited`, `dismissed`,
  uitgebreide `PlaceKind`) en `yard_features` (zonder `aerial_photo_id`; `source` alleen `user`).
- **API:** `05-api-en-toegang.md`, sectie Speelveld, zonder de luchtfotoroutes.
- **UI:** `06-schermen.md` #5, met de stappen 1–4 zonder de delen met "(sprint 3)".
- **Regels:**
  - **Veelhoek = harde grens.** Een doel buiten de veelhoek kan niet bestaan. Toevoegen, verslepen of aanzetten
    buiten de veelhoek geeft een 422. Een nieuwe veelhoek zet doelen erbuiten uit.
  - Het voorstel bevat alleen doelen binnen de veelhoek (`shapely` `covers`, net als nu `contains`).
  - **Cirkel:** middelpunt = basis (`base_lat`/`base_lon`, of het zwaartepunt van de veelhoek als die leeg is).
    `radius_m` 20–150, `0 < warning_margin_m < radius_m`. Een punt is:
    - `inside` als `d ≤ r − marge`
    - `warning` als `r − marge < d ≤ r`
    - `outside` als `d > r`

    Deze indeling (`circle_zone(d, r, marge)`) is deterministisch en getest. Later gebruikt de controller hem.
  - **Voorstel** (`make_map.py` `extract` + selectie), als volgt:
    1. Erf-doelen eerst (eigen doelen, prioriteit 0), daarna OSM op prioriteit en afstand.
    2. Hetzelfde type binnen 3 m wordt ontdubbeld.
    3. Hooguit 3 waterpunten en hooguit 20 doelen in totaal.
    4. Samenvoegen op `osm_id`. Bestaande doelen met `user_edited` of `dismissed` blijven ongemoeid. Een bestaand,
       niet-aangepast OSM-doel krijgt de nieuwe positie, naam en soort.
  - **Privacy:** een gebouw dat niet de basis is krijgt nooit een label of doel. De bronvermelding
    "© OpenStreetMap-bijdragers (ODbL)" staat op de SVG en in `playfield.json` (`attribution`).
  - Geen Google-data. `erf.geojson` bestaat alleen als testfixture en wordt niet in de app geïmporteerd.

## Buiten scope

- Een eigen luchtfoto uploaden en uitlijnen, en de AI-scan: dat is **sprint 3**.
- De export naar de ESP32 (middelpunt, straal en marge via `contract/messages.json`): komt met GPS in sprint 6
  (todo `.todos/contract/speelveldgrens-naar-controller.md`).
- `erf.geojson` importeren of exporteren via de UI (todo
  `.todos/frontend/src/components/play-area/erf-geojson-importeren.md`).
- De kaart voor de speler (scherm Avontuur): komt als het verhaal er is (sprint 4).

## Werkafspraken (gelden voor elke fase)

- Lees eerst `CLAUDE.md` en `.claude/rules/*.md`. **Alle code in het Engels** (identifiers, enums, comments,
  commits); alleen teksten voor de gebruiker in het Nederlands. Geen `any`, geen suppressies zonder toelichting.
- Problemen buiten de scope gaan als todo in `.todos/` (skill `todo-beheer`). Onduidelijkheden die een besluit
  vragen gaan in `.docs/open-vragen/` (skill `open-vragen`).
- **Git:** de sprint draait op `sprint/2-speelveld-kaart`, vanaf `main`. Parallelle tracks werken in een eigen
  worktree op `sprint-2/fase-<n>-<track>` en committen alleen daar. Alleen de leider merget. Pushen alleen
  na akkoord van de gebruiker, aan het eind van de sprint. Engelse conventional commits met de Co-Authored-By-regel.
- **Bestandseigendom:** een parallelle track wijzigt alleen de bestanden in zijn eigendomslijst. Alleen fundament- of
  integratiefases wijzigen deze bestanden:
  - backend: modellen, migraties (`backend/alembic/**`), `models/__init__.py`, `api/v1/router.py`, `api/deps.py`,
    `core/config.py`, `main.py`, `tests/conftest.py`, `tests/factories.py`, `tests/fixtures/**`,
    `services/http.py`, `services/playfield/projection.py`, `services/playfield/__init__.py`;
  - frontend: `frontend/package.json`, `frontend/src/router/*`, `frontend/src/services/api.ts`,
    `frontend/src/services/playArea.ts`, `frontend/src/test/fixtures/*`, `content/help/categories.json`,
    `schema.d.ts`, `frontend/e2e/**`.
- Elke modelwijziging krijgt een **Alembic-migratie** (vanaf fase 1). Test een migratie eerst op een testdatabase
  (zie "Lokaal testen"), zowel vanaf een lege database als vanaf het schema van sprint 1.
- Na schema- of routewijzigingen: types genereren (`cd frontend && npm run generate:types` met de backend op
  :8200, of `npx openapi-typescript http://localhost:<poort>/openapi.json --output src/types/schema.d.ts`).
- Controles: backend `.venv/bin/pytest` en `.venv/bin/ruff check .`; frontend `npm run lint`, `npm run build`
  en `npm run test`; vanaf fase 1 ook `npm run test:e2e` (Playwright, zie fase 1). Voeg geen nieuwe meldingen toe.
- **Shell in worktrees:**
  - Verboden: `cd x && y` of `cd x; y`, `git -C`, heredocs en shell-lussen. De hook
    `.claude/hooks/worktree-shell-guard.py` weigert die met uitleg.
  - Eén frontend-testbestand: `npm --prefix frontend run test -- <bestand>`.
  - Backend vanuit de root van een worktree:
    `backend/.venv/bin/pytest --rootdir=backend -c backend/pyproject.toml backend/tests`.
  - Nooit twee pytest-runs tegelijk op dezelfde testdatabase.
  - Geen pipe (`| tail`) achter een testcommando waarvan de uitkomst telt.
- **Processen:** stop elk proces dat je start (uvicorn, vite, browser) voordat je rapporteert en drop je
  testdatabase; noem de PID's in je rapport.
- Schrijf tests bij wat je bouwt (skill `test-engineer`); een fase is pas klaar als de controles slagen.
- **Geen echte externe diensten in tests.** PDOK, Nominatim en Overpass gaan via `mock_http` (backend) en
  `page.route` (Playwright). PDOK-luchtfototegels worden in tests en e2e vervangen door een lokale placeholder-tegel.
- **Referentiegedrag:** bij twijfel over hoe iets moet werken (classificatie, selectie, tekenen) is
  `.docs/game-design/brainstorm/map-creator/make_map.py` leidend. Een bewuste afwijking noem je in je rapport.
- Documentatie (skill `documentatie`, "Tijdens een fase"): nieuwe route → `meta.help` en een conceptartikel in
  `frontend/src/content/help/`; nieuwe configuratievariabele → `docs/configuratie.md`; nieuw CLI-commando of
  beheertaak → `docs/beheer.md`. De rest schrijft de documentatie-agent bij het afsluiten van de sprint.
- Na elke fase schrijft de leider "Stand na fase N" in dit document en een faseverslag
  `verslag-fase-<n>-<titel>.md` in deze map.
- **Poorten:** deze app gebruikt Postgres **5434**, backend **8200**, frontend **5300**;
  testbackends van agents **8201–8209** (track A 8201, B 8202, C 8203, D 8204), end-to-end
  op **8210/5310**. Raak poorten van andere apps nooit aan (zie `appcreator ports`).

### Lokaal testen zonder de database van de gebruiker te raken

De pytest-suite gebruikt SQLite in het geheugen en heeft geen database nodig. Een draaiende testbackend (types
genereren, migratie testen, met de hand proberen) wel:

1. Testdatabase: `docker exec questgame-postgres createdb -U postgres questgame_<naam>_test`
   (de naam moet "test" bevatten).
2. Testbackend: `DATABASE_URL=postgresql+asyncpg://postgres:postgrespassword@localhost:5434/questgame_<naam>_test MQTT_ENABLED=false .venv/bin/uvicorn app.main:app --port <8201+>`.
3. Ruim daarna op: testbackend stoppen, `docker exec questgame-postgres dropdb -U postgres questgame_<naam>_test`.

## Besluiten (afgestemd met de gebruiker)

- **Kaart maken volgens de brainstorm** (25-10-2026): twee lagen (OSM + erf), voorstel van doelen, schetskaart en
  `playfield.json`. Het gedrag van `make_map.py` wordt overgenomen, de structuur niet.
- **Twee grenzen:** de cirkel rond de basis is de meetgrens (makkelijk te meten: X meter van huis). De veelhoek is de
  absolute spelgrens: buiten de veelhoek komt nooit een doel. **De veelhoek is verplicht** voor doelen, de OSM-laag
  en de kaart.
- **Erf intekenen op de PDOK-luchtfoto**, niet op Google-beelden. Een eigen luchtfoto en de AI-scan komen in sprint 3.
- **Alles aanpasbaar:** het systeem doet een voorstel en de gebruiker past het aan. Doelen en onderdelen zijn toe te
  voegen, te verslepen, te vervormen, te hernoemen, van soort te veranderen en te verwijderen. Er is een vast palet
  met onderdelen die de gebruiker vrij op de kaart zet.
- **Privacy** (ontwerp `08`): Claude krijgt later per doel soort, naam, afstand en richting, nooit coördinaten.
  Buurhuizen krijgen nooit een label of doel.
- **Plaats in de planning:** deze sprint komt vóór het verhaal (nu sprint 4), zodat quests meteen de nieuwe doelen
  gebruiken.
- **Alembic nu inrichten** (leider, volgt uit het datamodel): `create_all` voegt geen kolommen toe aan bestaande
  tabellen, en de app draait mogelijk al in productie met data uit sprint 1. Omdat de deploybestanden niet mogen
  veranderen, draait de migratie in de lifespan (zie fase 1).
- **Kompasrichting in het Engels in de API** (taalconventie): `N`, `NE`, `E`, `SE`, `S`, `SW`, `W`, `NW`. De frontend
  vertaalt naar `N`, `NO`, `O`, `ZO`, `Z`, `ZW`, `W`, `NW`.
- **Playwright in fase 1** (verbetervoorstel 7 uit sprint 1, todo `e2e-tests-met-playwright.md`): deze sprint gaat
  vooral over slepen en tekenen op een kaart, en dat is met unittests slecht te controleren.
- **`fetch-osm` verdwijnt** in fase 3. Hij wordt vervangen door `map/refresh`, en `services/osm_places.py` wordt
  opgeruimd.

## Fase 1 – Fundament (sequentieel)

**Doel**: datamodel, migraties, schema's, stubs, gedeelde helpers, fixtures en e2e-opzet vastleggen, zodat vier tracks
zonder overleg naast elkaar kunnen bouwen.

### Backend

- **Alembic** (skill `database-architect`):
  - `backend/alembic.ini` en `backend/alembic/` (async `env.py` op `settings.DATABASE_URL`).
  - Revisie `0001_baseline` legt het schema van sprint 1 vast.
  - Revisie `0002_playfield_v2` voegt toe:
    - op `play_areas`: `address`, `base_lat`, `base_lon`, `radius_m` (default 50), `warning_margin_m` (default 10),
      `map_layers` (JSON, none_as_null), `osm_fetched_at`;
    - op `places`: `user_edited` en `dismissed` (bool, default false, server_default);
    - de tabel `yard_features` (`play_area_id` FK met cascade, `kind`, `geometry` JSON, `label`, `crown_radius_m`,
      `needs_check`, `source`).
  - `main.py`: de lifespan roept een functie `run_migrations()` aan (in `backend/app/db/migrations.py`). Die doet:
    - een database zonder `alembic_version` maar mét `play_areas` → `stamp 0001_baseline`;
    - daarna `upgrade head`.

    `create_all` verdwijnt uit de lifespan. Tests blijven `create_all` gebruiken op SQLite.
  - Een test `test_migrations.py` (Postgres, overgeslagen zonder `TEST_DATABASE_URL`) controleert dat `upgrade head`
    vanaf leeg gelijk is aan de modellen (`alembic check`).
- **Gedeelde HTTP-helpers** (todo `http-fout-en-client-naar-gedeelde-plek`): verplaats `ExternalServiceError`,
  `HttpClient`, `get_http_client` en `RateLimiter` naar `backend/app/services/http.py`. `geocoding.py` en
  `osm_places.py` importeren daarvandaan.
- **Config** (`core/config.py` + `docs/configuratie.md`):
  - `PDOK_LOCATIESERVER_URL`
  - `OVERPASS_URLS`: lijst; `OVERPASS_URL` blijft als eerste waarde, met als reserve
    `https://overpass.kumi.systems/api/interpreter`
  - `PLAYFIELD_DEFAULT_RADIUS_M = 50`
  - `PLAYFIELD_MAX_TARGETS = 20`
- **Modellen:** `PlayArea` en `Place` uitbreiden; nieuw `backend/app/models/yard_feature.py` (`YardFeature`),
  geregistreerd in `models/__init__.py`.
- **Schema's** (`schemas/play_area.py`, plus nieuw `schemas/yard_feature.py` en `schemas/playfield.py`):
  - `PlaceKind` + `water`, `bridge`, `gate`, `stile`, `post_box`, `info_board`, `waste_basket`, `street_lamp`,
    `flagpole`, `shed`, `lawn`, `yard`, `path`.
  - `CompassDirection` (`N`…`NW`).
  - `CircleZone` (`inside`, `warning`, `outside`).
  - `PlaceRead` + `number`, `distance_m`, `direction`, `bearing_deg`, `user_edited`. Dismissed doelen worden niet
    teruggegeven.
  - `PlaceUpdate` + `lat`/`lon` (alleen samen), `kind`.
  - `PlayAreaRead` + `address`, `base` (`{lat, lon, found}`), `radius_m`, `warning_margin_m`, `warning_radius_m`,
    `has_map_layers`, `osm_fetched_at`, `yard_features`.
  - `PlayAreaUpdate` + `address`, `base_lat`/`base_lon`, `radius_m`, `warning_margin_m` (alle optioneel; zie
    PATCH-semantiek).
  - `YardKind`, `YARD_GEOMETRY: dict[YardKind, Literal["Point","LineString","Polygon"]]`, `YardFeatureCreate`,
    `YardFeatureRead`, `YardFeatureUpdate`, `GeoJsonPoint`, `GeoJsonLineString`.
  - `MapRefreshResult` (`added`, `updated`, `kept_edited`, `base_found`, `layer_counts`).
  - `Playfield` (het `playfield.json`-formaat, zie track A).
- **Gedeelde rekenkern** `backend/app/services/playfield/__init__.py` + `projection.py` (pure functies, met tests in
  `test_playfield_projection.py`):
  - `LocalProjection(lat0, lon0)` (`to_xy`, `to_latlon`), uit `Proj`;
  - `distance_and_bearing(base, point) -> (distance_m, bearing_deg, CompassDirection)`, uit `bearing_label`;
  - `circle_polygon(center, radius_m, n=64)` en `circle_zone(distance_m, radius_m, margin_m)`.
- **Gedeelde response-bouwers**: in `services/play_area.py` (eigendom track B, maar in het fundament al werkend):
  - `build_place_read(place, base) -> PlaceRead`
  - `build_play_area_read(play_area) -> PlayAreaRead`: doelen genummerd op afstand, alleen aan-staande doelen
    krijgen een `number`, gelijke afstand op `id`
  - `build_yard_feature_read(feature)`

  Track A roept ze aan maar wijzigt ze niet.
- **Endpoint-stubs** (501, met `responses=` volgens de foutcodetabel):
  - `endpoints/play_area.py` (uitgebreid PUT/PATCH/DELETE): track B.
  - nieuw `endpoints/yard_features.py`: track B.
  - nieuw `endpoints/play_area_map.py` (`POST /play-area/map/refresh`, `GET /play-area/map.svg` met
    `media_type="image/svg+xml"`, `GET /play-area/playfield.json`): track A.

  Alle drie geregistreerd in `api/v1/router.py` met `dependencies=protected`. `fetch-osm` blijft tot fase 3 werken.
- **Contracttests** (verwachten 501 van de stubs):
  - `test_contract_yard_features.py`: B
  - `test_contract_play_area_map.py`: A
  - `test_contract_play_area.py` aangevuld: B
- **Fixtures** `backend/tests/fixtures/playfield/`:
  - `osm_raw.json`, `erf.geojson` en `expected_playfield.json` (kopieën uit de brainstorm);
  - `README.md` met de herkomst. `erf.geojson` is van Google overgetrokken: alleen voor tests.
- **Factories** (`tests/factories.py`):
  - `MEENSCHARWEG_BASE = (52.98491268, 5.86354759)`;
  - `meenscharweg_polygon()`: een rechthoek van ±70 × 70 m rond de basis die het hele erf en de sloot op 32 m omvat;
    controleer dit tegen de doelen van `expected_playfield.json`;
  - `make_yard_feature(...)`;
  - `load_fixture(name)`;
  - `yard_features_from_fixture()`: zet `erf.geojson` om naar `YardFeature`-rijen en eigen doelen, via een kleine
    testhelper zonder app-import;
  - `OVERPASS_MEENSCHARWEG` = `osm_raw.json`;
  - `PDOK_SAMPLE`.

### Frontend

- Types genereren (`schema.d.ts`) en exporteren via `frontend/src/types/playArea.ts`.
- `frontend/src/services/playArea.ts`: dunne functies voor alle nieuwe routes:
  - `updatePlayArea`
  - `refreshMap` (timeout 75 s, hernoem `FETCH_OSM_TIMEOUT_MS` naar `MAP_REFRESH_TIMEOUT_MS`)
  - `getMapSvg` (`responseType: 'text'`)
  - `getPlayfieldJson`
  - `listYardFeatures`, `createYardFeature`, `updateYardFeature`, `deleteYardFeature`
  - `updatePlace` (met `lat`/`lon`/`kind`)

  Dit bestand is daarna van niemand; tracks gebruiken het alleen.
- `frontend/src/test/fixtures/playArea.ts` uitbreiden. Per schermtoestand:
  - `playAreaNoBoundary`
  - `playAreaBoundaryCircle` (veelhoek + cirkel, geen doelen of onderdelen)
  - `playAreaWithTargets`: de 10 doelen van Meenscharweg met nummer, afstand en richting, waaronder een
    `user_edited` en een uitgezet doel
  - `playAreaWithYard`: alle 15 `YardKind`s minstens één keer
  - `mapRefreshResult`, `mapRefreshEmpty`
  - `mapSvgSample`: de `map.svg` van de brainstorm als string
  - `yardFeatureCreated`
- `PLAY_AREA_MESSAGES` (in `composables/usePlayArea.ts`) aanvullen met de nieuwe acties, zodat C en D dezelfde teksten
  gebruiken: `refreshMap`, `movePlace`, `changePlaceKind`, `deletePlace` (zonder 409), `addYardFeature`,
  `updateYardFeature`, `deleteYardFeature`, `loadMap`. Alle teksten komen uit de foutcodetabel. Daarna is het bestand
  van track C.
- **Playwright** (`frontend/e2e/`, `playwright.config.ts`, script `test:e2e`, `@playwright/test` in
  `devDependencies`; todo `e2e-tests-met-playwright.md`):
  - De config start een testbackend op **8210** (SQLite-bestand of testdatabase, `MQTT_ENABLED=false`,
    `APP_PASSWORD=e2e`) en Vite op **5310** met `VITE_PROXY_TARGET`.
  - `e2e/support/mocks.ts`:
    - `page.route` voor PDOK-tegels (placeholder-png) en OSM-tegels;
    - de backend roept PDOK, Nominatim en Overpass zelf aan. Daarvoor komt een testvlag
      `EXTERNAL_FIXTURES_DIR` (alleen als `DEBUG` aan staat). `services/http.py` beantwoordt dan bekende URL's uit
      bestanden in die map (`osm_raw.json`, PDOK-antwoord), zodat e2e niets naar buiten stuurt.
  - Eén rooktest `e2e/play-area.smoke.spec.ts`: inloggen, `/speelveld` opent, de kaart is zichtbaar.
  - Houd het klein. De integratie schrijft de echte flowtest.

### Foutcodetabel

Enige bron voor statuscodes, ook voor tests en e2e. "Tekst" = wat de gebruiker ziet: altijd de frontendtekst uit
`PLAY_AREA_MESSAGES` (de backend-`detail` wordt nooit getoond, conventie `useApiError`).

| Endpoint | Status | Wanneer | Tekst (frontend) |
| :--- | :--- | :--- | :--- |
| alle | 401 | geen cookie | "Log opnieuw in" |
| `PUT /play-area` | 422 | ongeldige veelhoek; `radius_m` buiten 20–150; marge ≤ 0 of ≥ straal; alleen `base_lat` of alleen `base_lon` | "Controleer de invoer: …" (per veld, zie `save`) |
| `GET /play-area/geocode` | 502 | PDOK én Nominatim falen of zijn te traag | "Het adres kon niet worden gezocht, probeer het later opnieuw" |
| `POST /play-area/map/refresh` | 409 | geen veelhoek | "Teken eerst je speelveld" |
| `POST /play-area/map/refresh` | 502 | alle Overpass-servers falen of zijn te traag (60 s per server) | "De kaart kon niet worden opgehaald, probeer het later opnieuw" |
| `GET /play-area/map.svg`, `GET /play-area/playfield.json` | 409 | geen veelhoek | "Teken eerst je speelveld" |
| `POST /play-area/places` | 409 / 422 | geen veelhoek / buiten de veelhoek | "Teken eerst je speelveld" / "Deze plek ligt buiten het speelveld" |
| `PATCH /play-area/places/{id}` | 404 / 422 | niet gevonden of `dismissed` / verslepen of aanzetten buiten de veelhoek, of alleen `lat` | "Niet gevonden" / "Deze plek ligt buiten het speelveld" |
| `DELETE /play-area/places/{id}` | 404 | niet gevonden of al `dismissed` | "Niet gevonden" |
| `POST /play-area/yard-features` | 409 / 422 | geen veelhoek / geometrie past niet bij `kind`, ongeldige geometrie, `crown_radius_m` buiten 0,5–15 of bij een niet-boom | "Teken eerst je speelveld" / "Controleer de invoer" |
| `PATCH /play-area/yard-features/{id}` | 404 / 422 | niet gevonden / als bij POST, ook een `kind` met een ander geometrietype zonder nieuwe `geometry` | "Niet gevonden" / "Controleer de invoer" |
| `DELETE /play-area/yard-features/{id}` | 404 | niet gevonden | "Niet gevonden" |

Erf-onderdelen mogen buiten de veelhoek liggen: het zijn tekeningen, geen doelen. Op de kaart vallen ze buiten de
veelhoek in het verduisterde deel.

### PATCH-semantiek

- `PUT /play-area`: een veld dat ontbreekt blijft ongewijzigd (`exclude_unset`), zodat de huidige frontend blijft
  werken tot fase 2. `base_lat`/`base_lon` expliciet `null` (beide) = basis wissen; dan geldt het zwaartepunt.
  `boundary: null` mag niet (422).
- `PATCH /play-area/places/{id}`:
  - weglaten = ongewijzigd; geen `null` voor `name`, `kind` en `enabled`;
  - `lat` en `lon` alleen samen;
  - `name`, `kind`, `lat`/`lon` op een OSM-doel → `user_edited = true`.
- `PATCH /play-area/yard-features/{id}`:
  - weglaten = ongewijzigd;
  - `label: null` wist het label;
  - `crown_radius_m: null` → de standaard 2,5 (alleen bij `tree`);
  - `geometry` vervangt de hele geometrie.

### Gedeelde weergaveregels

- `distance_m` wordt in de backend afgerond op 1 decimaal. De frontend toont het als een heel getal met "m" en de
  vertaalde richting ("17 m NW").
- **Nummering:** door de backend, op afstand oplopend, gelijke afstand op `id`. Alleen aan-staande doelen krijgen een
  nummer; uitgezette doelen hebben `number: null` en staan onderaan.
- **Richting:** `bearing_deg` op een heel getal. `CompassDirection` in sectoren van 45°, waarbij N van −22,5 tot
  22,5 loopt (zoals `bearing_label`).

### Navigatie

Geen nieuwe route. `/speelveld` krijgt tabs. `meta.help` blijft `speelveld/speelveld`; de tracks schrijven
conceptartikelen voor hun stap.

### Uitgangspunten voor de tracks

- Contract = de schema's, de foutcodetabel en de fixtures van deze fase.
- Track A en B raken elkaars bestanden niet. A schrijft doelen weg via `Place`-rijen in `services/play_area_map.py`
  en gebruikt de bouwers van B alleen.

## Fase 2 – Kaartmotor, speelveld-API, editor en kaartstap (parallel)

**Doel**: vier tracks bouwen tegelijk de kaartmotor (A), de speelveld-API (B), de editor (C) en de doelen- en
kaartstap (D).

### Track A – Kaartmotor (backend)

- Eigendom: `backend/app/services/playfield/geometry.py`, `overpass.py`, `classify.py`, `extract.py`, `yard.py`,
  `targets.py`, `render_svg.py`, `export.py`, `backend/app/services/play_area_map.py`,
  `backend/app/api/v1/endpoints/play_area_map.py`, `backend/tests/test_playfield_*.py` (behalve
  `test_playfield_projection.py`), `backend/tests/test_contract_play_area_map.py`,
  `backend/tests/test_flow_map.py`, `docs/onderdelen/game-map.md`
- **Port van `make_map.py`** naar pure functies op dataclasses. Engelse namen; de Nederlandse labels voor doelen
  ("Bankje", "Sloot") blijven, want het zijn gebruikersteksten.
  - `overpass.py`: `build_query(lat, lon, radius)` (`around` + `is_in`/`pivot`, `out geom`, straal `r*1.4+10`
    gerekend vanaf de verste hoek van de veelhoek of de cirkel, de grootste van beide) en `fetch_osm(client, …)`
    over `OVERPASS_URLS` met reserve.
  - `classify.py`: `classify_area`, `classify_poi`, de stijlen en breedtes; water krijgt de `name`-tag of een
    soortlabel.
  - `extract.py`:
    - `extract(osm, projection) -> MapLayers` (vlakken, wegen, paden, waterlopen, barrières, gebouwen, bomen,
      kandidaten);
    - `find_base_building`;
    - multipolygonen via `join_rings`.
  - `yard.py`: `YardFeature`-rijen en eigen doelen → dezelfde `MapLayers`-structuur (`load_extra`). Een schuur-doel in
    een gebouw maakt het een eigen bijgebouw. Een onbekend `kind` geeft een log-waarschuwing en geen crash.
  - `targets.py`: `propose_targets(candidates, own_places, boundary, base)`: selectie, ontdubbelen, water ≤ 3,
    ≤ `PLAYFIELD_MAX_TARGETS`, en alleen binnen de veelhoek.
  - `render_svg.py`: `render_svg(layers, play_area) -> str`, zoals `render_svg` uit het prototype, met twee
    verschillen:
    - het masker is buiten de **veelhoek** (evenodd: rechthoek + veelhoek);
    - de cirkel met oranje waarschuwingsrand en rode rand wordt rond de **basis** getekend.

    Verder: label "GRENS · 50 m", kompas, schaalbalk, bronvermelding als `<text>`. Geen emoji en geen externe
    fonts; de SVG gebruikt een generieke font-stack. Doelnummers komen uit `build_play_area_read`.
  - `export.py`: `build_playfield(play_area, layers) -> Playfield`, met:
    - de velden van de brainstorm-`playfield.json`;
    - `boundary_polygon` (de veelhoek) en `circle` (`center`, `radius_m`, `warning_radius_m`);
    - `attribution`;
    - doelen met `source` (`osm`/`custom`) en richting volgens de weergaveregels.
- `services/play_area_map.py`:
  - `refresh_map(session, client)`: basis bepalen, Overpass, `extract`, `map_layers` opslaan in WGS84, het
    basisgebouw markeren en `base_found` zetten, `propose_targets` en samenvoegen in `places` (regels: zie Gewenste
    situatie).
  - `load_layers(play_area)`: `map_layers` + `yard_features` → `MapLayers` voor `render_svg` en `export`.
- Endpoints in `play_area_map.py` volgens de foutcodetabel.
- **Golden tests** (`test_playfield_golden.py`) op de fixtures met `meenscharweg_polygon()`:
  - het basisgebouw wordt gevonden;
  - de 10 doelen van `expected_playfield.json` komen terug, met afstand (±0,5 m) en richting (naar het Engels
    omgezet);
  - `counts` zijn gelijk;
  - geen doel buiten de veelhoek, ook niet met een kleinere veelhoek;
  - buurhuizen hebben geen label of doel: geen `<text>` binnen de bbox van een niet-basisgebouw, en geen doel met een
    gebouw als bron;
  - de SVG is te parsen met `xml.etree`, bevat de bronvermelding, geen emoji en geen `http`-fonts;
  - een onbekend `kind` geeft `caplog` met een waarschuwing.
- `test_flow_map.py`: veelhoek opslaan → `map/refresh` (Overpass gemockt met `osm_raw.json`, via `mock_http`) → doel
  hernoemen (via de DB) → opnieuw `refresh` → het hernoemde doel blijft → `map.svg` en `playfield.json` zijn 200.
- **Visuele check:** render de SVG van de fixture naar PNG (bijvoorbeeld via een headless browser of `cairosvg` als
  dev-only) en zet hem naast `speelveld/map.svg` van de brainstorm. Beschrijf de verschillen in je rapport.
- Conceptdocumentatie: `docs/onderdelen/game-map.md` (lagen, selectieregels, privacyregel, `playfield.json`-formaat).

### Track B – Speelveld-API (backend)

- Eigendom: `backend/app/services/play_area.py`, `backend/app/services/geocoding.py`,
  `backend/app/services/yard_features.py`, `backend/app/api/v1/endpoints/play_area.py`,
  `backend/app/api/v1/endpoints/yard_features.py`, `backend/tests/test_play_area.py`, `test_places.py`,
  `test_geocoding.py`, `test_yard_features.py`, `test_contract_play_area.py`, `test_contract_yard_features.py`,
  `test_flow_play_area.py`, `docs/onderdelen/speelveld.md`, `docs/onderdelen/pdok.md`
- **Geocoding:** PDOK Locatieserver eerst (`fq=type:adres`, `rows=5`, `weergavenaam`, `centroide_ll`), Nominatim als
  reserve (rate limiter blijft). Unieke, korte namen; dat lost de todo `adresresultaten-dubbel-en-lang` voor PDOK op.
- **`update_play_area`:** de nieuwe velden en de validatie (zie de foutcodetabel). Het middelpunt blijft het
  zwaartepunt van de veelhoek. Doelen buiten een nieuwe veelhoek gaan uit (bestaand gedrag).
- **Doelen:**
  - PATCH: verslepen binnen de veelhoek, soort, hernoemen; zet `user_edited` op OSM-doelen.
  - DELETE: een eigen doel wordt verwijderd, een OSM-doel wordt `dismissed`. `OsmPlaceNotDeletableError` vervalt.
  - `get_play_area` filtert dismissed doelen.
- **Erf-onderdelen:** CRUD in `services/yard_features.py`:
  - controle geometrie ↔ `YARD_GEOMETRY`;
  - geldige geometrie (shapely `is_valid`; een lijn heeft ≥ 2 punten);
  - `crown_radius_m` alleen bij `tree`.
- Tests per foutcodetabelrij; de contracttests zonder 501. `test_flow_play_area.py` bijwerken naar de nieuwe stroom
  (zonder `map/refresh`, dat is A).
- Conceptdocumentatie: `docs/onderdelen/speelveld.md` (twee grenzen, regels) en `docs/onderdelen/pdok.md`
  (Locatieserver, luchtfoto, bronvermelding).

### Track C – Grenzen en erf-editor (frontend)

- Eigendom: `frontend/src/views/play-area/PlayAreaView.vue`, `frontend/src/components/play-area/PlayAreaMap.vue`,
  `BoundaryControls.vue`, `YardPalette.vue`, `YardEditor.vue`, `YardFeaturePanel.vue`, `AddressSearch.vue`,
  `AddPlaceDialog.vue`, `PlaceNameDialog.vue`, `frontend/src/composables/usePlayArea.ts`,
  `frontend/src/lib/places.ts`, `frontend/src/lib/yard.ts`, `frontend/src/lib/tiles.ts`,
  `frontend/src/content/help/speelveld/speelveld.md`, `frontend/src/content/help/speelveld/erf-intekenen.md`
  (+ specs)
- `PlayAreaView.vue` wordt een tabblad-scherm (shadcn `Tabs`) met stap 1 Grenzen, 2 Erf, 3 Doelen en 4 Kaart.
  Zonder veelhoek staan 2–4 uit. Stap 3 en 4 krijgen een plek (slot of placeholder) voor de componenten van
  track D; de integratie koppelt ze.
- **Stap 1:**
  - `AddressSearch` zet de basis.
  - De basis is een versleepbare marker.
  - Geoman-veelhoek zoals nu.
  - `BoundaryControls.vue`: schuiven voor straal en marge, met live een cirkel (`L.circle`) en een gestippelde
    oranje binnenrand.
  - "Opslaan" alleen bij een wijziging.
- **Stap 2:**
  - `lib/tiles.ts`: PDOK-luchtfoto (WMTS EPSG:3857, `maxNativeZoom` 19, `maxZoom` 21, bronvermelding) en OSM.
    Een laagwisselaar. Een `tileerror` geeft de melding "Luchtfoto niet beschikbaar" en schakelt naar OSM.
  - `lib/yard.ts`: `YARD_PALETTE` (soort → Nederlandse naam, lucide-icoon, geometrie, kleur uit de stijlen van het
    prototype, als tokens of constante waarden, volgens de design-rules).
  - `YardPalette.vue`: kiezen. Een punt plaats je met een klik, een lijn of vlak met Geoman `Line`/`Polygon`.
  - `YardEditor.vue`: de onderdelen als Leaflet-lagen:
    - Geoman drag-mode = verschuiven, edit-mode = vervormen;
    - een boom is een `L.circle` met de kroonstraal, met een sleepbare rand-handle;
    - elke wijziging gaat via `updateYardFeature` (met een debounce).
  - `YardFeaturePanel.vue`: soort (alleen soorten met dezelfde geometrie), label, "Nog controleren", verwijderen.
- **Doelen slepen op de kaart** (`PlayAreaMap.vue`): genummerde markers (`L.divIcon`, `bg-primary`) zijn
  versleepbaar. Bij een 422 springt de marker terug en verschijnt de toast "Deze plek ligt buiten het speelveld".
- **`usePlayArea.ts`:** acties `saveBoundary` (met cirkel en basis), `movePlace`, `addYardFeature`,
  `updateYardFeature`, `removeYardFeature`, `refreshMap`. De state wordt bijgewerkt met de backend-respons.
- Werk tegen de fixtures uit fase 1. Specs voor de tabs (uit zonder veelhoek), `BoundaryControls`, palet → aanmaken,
  slepen → PATCH, terugspringen bij 422 en `tileerror` → OSM.
- Conceptartikel `erf-intekenen.md`. Werk `speelveld.md` bij voor de stappen.

### Track D – Doelen en kaartstap (frontend)

- Eigendom: `frontend/src/components/play-area/PlaceList.vue`, `TargetEditDialog.vue`, `GameMapPanel.vue`,
  `MapLegend.vue`, `frontend/src/composables/usePlayfieldMap.ts`, `frontend/src/lib/compass.ts`,
  `frontend/src/content/help/speelveld/doelen.md`, `frontend/src/content/help/speelveld/game-map.md` (+ specs)
- `lib/compass.ts`: `CompassDirection` → Nederlands (`NE` → "NO") en `formatDistance` (weergaveregels).
- `PlaceList.vue` (presentational, props/emits zoals nu):
  - nummer, soort-icoon, naam, "17 m NW", bron, aan/uit;
  - acties hernoemen of soort wijzigen (`TargetEditDialog.vue`) en verwijderen (bevestiging; bij OSM: "komt niet
    terug bij een nieuw voorstel");
  - een badge "aangepast" bij `user_edited`;
  - de knop "Voorstel maken" (emit `refresh`, met wachttoestand "Dit kan tot een minuut duren");
  - lege toestanden volgens `06-schermen.md`.
- `GameMapPanel.vue` + `MapLegend.vue`, de stap Kaart:
  - de SVG van `getMapSvg` inline (via `v-html` op een door de eigen backend gemaakte SVG; noem in het component
    waarom dat veilig is);
  - legenda en doelenlijst zoals `map.html`, met lucide-iconen in plaats van emoji;
  - knop "playfield.json downloaden".
  - `usePlayfieldMap.ts` laadt en ververst de SVG na wijzigingen (een eenvoudige `reload()` die de view aanroept).
- Specs tegen de fixtures (`mapSvgSample`, `playAreaWithTargets`): nummering en afstand, vertaling van de richting,
  bevestiging bij verwijderen, de download.
- Conceptartikelen `doelen.md` (vervangt in fase 3 `plekken-ophalen.md` en `eigen-plekken.md`) en `game-map.md`.

## Fase 3 – Integratie (sequentieel)

**Doel**: tracks samenvoegen, stap 3 en 4 koppelen, het oude ophalen opruimen, types genereren en stroom A end-to-end
testen.

- Merge in deze volgorde, met controles na elke stap: A en B (backend), daarna C en D (frontend).
- `PlayAreaView.vue`: `PlaceList`, `TargetEditDialog` en `GameMapPanel` in stap 3 en 4. `refreshMap` vanuit de lijst.
  Na elke wijziging aan doelen of onderdelen wordt de kaart opnieuw geladen.
- **Opruimen:**
  - `POST /play-area/places/fetch-osm`, `services/osm_places.py`, `merge_osm_places`, `FetchOsmResult` en
    `test_osm_places.py`;
  - frontend `fetchOsm`;
  - de oude hulpartikelen `plekken-ophalen.md` en `eigen-plekken.md` (opgaan in `doelen.md`, met een
    `docs.spec.ts`-controle).
- Types opnieuw genereren. Controleer de frontendfixtures tegen echte responses: zet `playAreaWithTargets` naast een
  echte `GET /play-area` na een refresh met de fixture.
- **E2E** (`frontend/e2e/play-area.spec.ts`, met `EXTERNAL_FIXTURES_DIR` = de playfield-fixtures):
  1. Inloggen.
  2. Adres "Meenscharweg 39" kiezen.
  3. De veelhoek tekenen (vier klikken, zie de tips in de todo).
  4. Straal 50 en opslaan.
  5. Erf: twee bomen en een pad uit het palet zetten en één boom verslepen.
  6. Doelen: "Voorstel maken", nummer 1 hernoemen en een doel naar buiten de veelhoek slepen. Dat faalt volgens de
     foutcodetabel en de marker springt terug.
  7. Kaart: de SVG is zichtbaar en `playfield.json` is te downloaden.

  Ook op 390 px breed en in beide thema's.
- **Visuele vergelijking:** een screenshot van stap 4 voor de fixture naast `speelveld/map.html`; verschillen in het
  faseverslag.
- Bestaande todo's voor wat buiten de scope valt (aangemaakt bij het voorbereiden):
  `.todos/contract/speelveldgrens-naar-controller.md` en
  `.todos/frontend/src/components/play-area/erf-geojson-importeren.md`.
- Oplossen of bijwerken: de todo's uit "Huidige situatie".

## Stand na fase 1 (Fundament) – klaar

Laatste commit `71f0250`. Controles: `pytest` 325 geslaagd (3 Postgres-tests overgeslagen zonder `TEST_DATABASE_URL`), ruff schoon, frontend lint/build schoon, `npm run test` 218/218, `npm run test:e2e` 1/1.

### Besluiten (herzien in fase 1) – contract voor de tracks
- **`meenscharweg_polygon()` is ±100 × 88 m** (x −48…52, y −38…50 m rond de basis), niet 70 × 70: "Doorgang naar het weiland" ligt op 41,7 m. `test_factories.py` bewaakt dat alle doelen en het erf erin liggen.
- **GeoJSON-types** staan in `schemas/geojson.py` (`GeoJsonPoint`, `GeoJsonLineString`, `GeoJsonPolygon`, `GeoJsonGeometry`), opnieuw geëxporteerd uit `play_area.py` en `yard_feature.py`.
- **`base.found`** = `play_area.map_layers["base_building_found"]`. Track A zet die sleutel bij `refresh_map`.
- **`Playfield`** (`schemas/playfield.py`): doelen onder `pois` (`id` = nummer, plus `place_id`, Engelse `kind`/`direction`); `boundary` = cirkel als veelhoek (zoals de brainstorm), plus `boundary_polygon` en `circle`. Geen `extra_source`.
- **Validatie in schema's:** `PlayAreaUpdate` (basis alleen samen, marge < straal als beide meekomen) en `YardFeatureCreate/Update` (soort ↔ geometrie, kroonstraal alleen bij boom, 0,5–15, lijn ≥ 2 punten) geven al 422. Track B voegt toe: shapely `is_valid`, soortwissel tegen het opgeslagen onderdeel, marge tegen de opgeslagen straal.
- **Volgorde `places`:** genummerde doelen op afstand, dan uitgezette op afstand. POST/PATCH op een doel geeft het terug met nummer.

### Backend
- Alembic: `backend/alembic.ini`, `backend/alembic/env.py`, revisies `0001_baseline`, `0002_playfield_v2`. `app/db/migrations.py`: `run_migrations(engine=None)`, `alembic_config()`; `main.py` roept het aan i.p.v. `create_all`. Migraties gebruiken `func.now()` (ook SQLite).
- `services/http.py`: `ExternalServiceError`, `HttpClient`, `get_http_client`, `RateLimiter`, `fixture_transport()`, `fixtures_dir()` (alleen met `DEBUG`; bestanden `osm_raw.json`, `pdok_locatieserver.json`, `nominatim.json`; onbekend → 503).
- Config: `OVERPASS_URLS` (leeg → `[OVERPASS_URL, OVERPASS_FALLBACK_URL]`), `PDOK_LOCATIESERVER_URL`, `PLAYFIELD_DEFAULT_RADIUS_M`, `PLAYFIELD_MAX_TARGETS`, `EXTERNAL_FIXTURES_DIR`.
- Modellen: `PlayArea` (+ velden, relatie `yard_features`), `Place` (`user_edited`, `dismissed`), `models/yard_feature.py` `YardFeature`.
- Schema's: `play_area.py` (`PlaceKind`, `CompassDirection`, `CircleZone`, `BasePoint`, `PlaceRead`, `PlayAreaRead`, `PlayAreaUpdate`, `PlaceUpdate`, `MapRefreshResult`), `yard_feature.py` (`YardKind`, `YardSource`, `YARD_GEOMETRY`, `check_kind_geometry`, `DEFAULT_CROWN_RADIUS_M`, `YardFeatureCreate/Read/Update`), `playfield.py` (`Playfield`, `PlayfieldTarget`, `PlayfieldCircle`, `PlayfieldCounts`, `LatLon`).
- Rekenkern `services/playfield/projection.py`: `LocalProjection` (y naar het zuiden, zoals `Proj`), `bearing_from_xy`, `distance_and_bearing`, `circle_polygon`, `circle_zone`.
- Bouwers in `services/play_area.py`: `resolve_base`, `base_building_found`, `build_place_read(place, base, number=None)`, `build_place_reads`, `build_yard_feature_read`, `build_play_area_read`; `get_play_area` laadt erf-onderdelen en filtert dismissed.
- Stubs (501): `endpoints/play_area_map.py` (refresh, `map.svg`, `playfield.json`), `endpoints/yard_features.py` (GET/POST/PATCH/DELETE). `PUT /play-area` negeert adres, basis, straal en marge nog (track B).
- Fixtures `backend/tests/fixtures/playfield/`: `osm_raw.json`, `erf.geojson`, `expected_playfield.json`, `expected_map.svg`, `pdok_locatieserver.json`, `README.md`.
- Factories: `MEENSCHARWEG_BASE`, `MEENSCHARWEG_ADDRESS`, `MEENSCHARWEG_RECT_M`, `meenscharweg_polygon()`, `make_yard_feature`, `load_fixture`, `OVERPASS_MEENSCHARWEG`, `PDOK_SAMPLE`, `ERF_POI_KINDS`, `yard_features_from_fixture()` (dicts: 31 onderdelen, 9 eigen doelen), `make_meenscharweg(db, with_yard=True)`, `FIXTURES_DIR`.
- Tests: `test_playfield_projection.py`, `test_factories.py`, `test_play_area_builders.py`, `test_contract_play_area_map.py`, `test_contract_yard_features.py`, `test_http.py`, `test_migrations.py`.

### Frontend
- `types/schema.d.ts` gegenereerd; `types/playArea.ts` exporteert de nieuwe types (`CircleZone` met de hand).
- `services/playArea.ts`: `refreshMap`, `getMapSvg`, `getPlayfieldJson`, `listYardFeatures`, `createYardFeature`, `updateYardFeature`, `deleteYardFeature`; `updatePlayArea`/`updatePlace` uitgebreid; `MAP_REFRESH_TIMEOUT_MS`; `fetchOsmPlaces` blijft tot fase 3.
- `test/fixtures/playArea.ts`: `playAreaNoBoundary`, `playAreaBoundaryCircle`, `meenscharwegTargets`, `playAreaWithTargets` (sloot `user_edited`, Westpad uit), `yardFeatures`, `playAreaWithYard`, `mapRefreshResult`, `mapRefreshEmpty`, `mapSvgSample`, `yardFeatureCreate`, `yardFeatureCreated`; `test/fixtures/map.svg`.
- `PLAY_AREA_MESSAGES`: `refreshMap`, `movePlace`, `changePlaceKind`, `addYardFeature`, `updateYardFeature`, `deleteYardFeature`, `loadMap`; `deletePlace` zonder 409.
- `lib/places.ts`: labels en tijdelijke `MapPin`-iconen voor de nieuwe soorten (track C maakt ze af).
- Playwright: `playwright.config.ts` (backend 8210 met SQLite in `node_modules/.tmp`, `APP_PASSWORD=e2e`, `EXTERNAL_FIXTURES_DIR`; Vite 5310; `channel: 'chrome'`), `e2e/support/mocks.ts` (`mockTiles`, `blockExternal`, `login`, `E2E_PASSWORD`), `e2e/play-area.smoke.spec.ts`.

### Docs en todo's
- `docs/configuratie.md`, `docs/beheer.md` (migraties), `docs/testen.md`, `docs/onderdelen/openstreetmap.md`.
- Todo `http-fout-en-client-naar-gedeelde-plek` opgelost en verwijderd; `e2e-tests-met-playwright.md` bijgewerkt.

### Nog open
- Fase 2: tracks A–D. De e2e-spec `play-area.smoke.spec.ts` controleert dat de kaart zichtbaar is op `/speelveld` (track C past hem aan als de selector wijzigt).

## Stand na fase 2 (Tracks A–D) – klaar

Sprintbranch op `2b48c52`. Controles na alle merges: `pytest` 453 geslaagd / 3 overgeslagen, ruff schoon, frontend lint/build schoon, `npm run test` 312/312, `npm run test:e2e` 1/1. Geen mergeconflicten.

### Besluiten (herzien in fase 2)
- **`PUT /play-area` zonder veelhoek is toegestaan** (adres en basis mogen eerst); `boundary: null` blijft 422. (track B)
- **Geocode:** leeg PDOK-antwoord + falende Nominatim → 200 met `[]`; 502 alleen als beide falen. Namen zijn kort en uniek (ook Nominatim). (track B)
- **OSM-doelen die niet meer voorgesteld worden blijven staan** bij een refresh; het totaal kan dus boven 20 komen. Dismissed doelen tellen niet mee in de selectie. (track A; ter beoordeling in het sprintverslag)
- **`render_svg(layers, MapView)`**: de service bouwt `MapView` met de nummers uit `build_play_area_read`. Beeld = straal × 1,32 of veelhoek + 4 m. Dunne rand om de veelhoek. (track A)
- **Erf-kleuren** staan als `rgb(...)`-constanten in `lib/yard.ts` (kartografisch, volgen het thema niet; geen tokens). (track C)
- **Geen shadcn `Tabs`/`Slider`/`Select`:** reka-ui `Tabs*` direct, native range-inputs, native `<select>` in `TargetEditDialog`. (C, D)

### Backend
- `services/playfield/`: `geometry.py`, `classify.py`, `extract.py` (`MapLayers`, `layers_to_json`/`layers_from_json`, `find_base_building`), `yard.py` (`load_yard`, `own_candidates`, `mark_own_buildings`), `targets.py` (`propose_targets`), `overpass.py` (`build_query`, `fetch_osm`, 60 s per server), `render_svg.py`, `export.py` (`build_playfield(PlayAreaRead, layers, date)`).
- `services/play_area_map.py`: `refresh_map`, `load_layers`, `map_svg`, `playfield`; `endpoints/play_area_map.py` echt (409/502 volgens tabel).
- `services/geocoding.py`: `search_address` → `search_pdok`, reserve `search_nominatim`.
- `services/play_area.py`: `update_play_area(session, changes: dict)`, `update_place` (verslepen, soort, `user_edited`), `delete_place` (eigen → weg, OSM → `dismissed`); `OsmPlaceNotDeletableError` weg.
- `services/yard_features.py` + `endpoints/yard_features.py`: CRUD met shapely `is_valid`.
- Tests: `test_playfield_golden.py` (10 doelen ±0,5 m, privacy, SVG), `test_playfield_engine.py`, `test_flow_map.py`, `test_yard_features.py`, contracttests zonder 501.
- `fetch-osm`, `merge_osm_places`, `osm_places.py` staan er nog (opruimen in fase 3).

### Frontend
- `lib/places.ts` (iconen, `PlayAreaStep`), `lib/yard.ts` (`YARD_PALETTE`, `LEAFLET_MAP_KEY`, helpers), `lib/tiles.ts` (PDOK/OSM, `fallBackOnTileError`), `lib/compass.ts` (`compassLabel`, `formatDistance`, `formatDistanceDirection`).
- `usePlayArea.ts`: `saveBoundary(BoundaryChanges)`, `movePlace`, `yardFeatures`, `addYardFeature`, `updateYardFeature`, `removeYardFeature`, `refreshMap` (terugzetten bij fout).
- `PlayAreaMap.vue` (prop `step`, emits `base-change`, `place-move`, `aerial-unavailable`; slot), `YardEditor.vue`, `BoundaryControls.vue`, `YardPalette.vue`, `YardFeaturePanel.vue`.
- `PlayAreaView.vue`: tabs `play-area-tab-{boundary,yard,targets,map}`; placeholders `targets-panel-slot` (nu nog oude fetch-osm + `PlaceList`) en `game-map-panel-slot`. `TabsContent`-wrappers blijven in de DOM: test op `data-state`.
- `PlaceList.vue` (nieuwe props `showRefresh`, `refreshing`, `hasBoundary`, `confirmDelete`; emit `refresh`; testids `target-delete-dialog`, `target-delete-confirm`), `TargetEditDialog.vue` (`save(place, update)`, `v-model:open`), `GameMapPanel.vue` (props `playArea`, `svg`, `loading`, `error`, `downloading`; emits `download`, `retry`), `MapLegend.vue`, `usePlayfieldMap.ts` (`svg`, `reload`, `downloadPlayfield`).
- Help (draft): `erf-intekenen.md`, `doelen.md`, `game-map.md`; `speelveld.md` bijgewerkt.

### Docs en todo's
- `docs/onderdelen/game-map.md`, `speelveld.md`, `pdok.md` (door de leider gecommit, met indexregel). Todo `adresresultaten-dubbel-en-lang` opgelost.

### Nog open (fase 3)
- In `PlayAreaView`: `PlaceList` met `confirmDelete`, `showRefresh`, `refreshing`, `hasBoundary` + `TargetEditDialog` in stap 3, het oude bevestigingsdialoog weg; `GameMapPanel` + `usePlayfieldMap` in stap 4; kaart herladen na wijzigingen.
- Link naar `game-map.md` terug in `docs/onderdelen/speelveld.md`.
- Soortkeuze in `AddPlaceDialog` ("een soort en een naam", 06-schermen).
- `backend/tests/fixtures/playfield/README.md` verwijst mogelijk nog naar `.docs/brainstorm/` (verhuisd naar `.docs/game-design/brainstorm/`).
- Opruimen `fetch-osm` c.s., types opnieuw genereren, e2e stroom A, visuele vergelijking.

## Stand na fase 3 (Integratie) – klaar

Sprintbranch op `1b511fa`. Controles (leider): `pytest` 416 geslaagd / 3 overgeslagen, ruff schoon, lint/build schoon, `npm run test` 3× 309/309, `npm run test:e2e` 4/4.

### Besluiten (herzien in fase 3)
- `PlaceCreate.kind` (optioneel, standaard `custom`) toegevoegd voor de soortkeuze in `AddPlaceDialog`.
- `PlaceNameDialog.vue` vervalt; `AddPlaceDialog` is een eigen formulier (naam + soort). `lib/places.ts`: `PLACE_KIND_OPTIONS`, `PLACE_KIND_VALUES`.
- Kaart in stap 4 herlaadt via `mapStale` bij elke wijziging (doelen, erf, grenzen, voorstel), zodra stap 4 open is.

### Opgeruimd
- Backend: `fetch-osm`, `services/osm_places.py`, `merge_osm_places`, `fetch_osm_places`, `MAX_NEW_OSM_PLACES`, `FetchOsmResult`, `OVERPASS_FAILED`, `test_osm_places.py`, `OVERPASS_SAMPLE`.
- Frontend: `fetchOsmPlaces`, `fetchOsm`, de bijbehorende messages, types en fixtures.
- Hulp: `plekken-ophalen.md` en `eigen-plekken.md` → `doelen.md` (published); `docs.spec.ts` bewaakt `RETIRED_ARTICLES`.
- Verwijzingen naar `.docs/brainstorm/` → `.docs/game-design/brainstorm/`.

### Frontend en e2e
- `PlayAreaView.vue`: stap 3 `PlaceList` (`show-refresh`, `confirm-delete`) + `TargetEditDialog`; stap 4 `GameMapPanel` + `usePlayfieldMap`.
- Types opnieuw gegenereerd; fixtures bijgewerkt tegen echte responses (`center_*` = zwaartepunt, `osm_fetched_at`, `layer_counts`).
- `frontend/e2e/play-area.spec.ts`: stroom A stap 1–7 (desktop, donker) en 390 px in licht en donker.

### Todo's
- Opgelost: `overpass-traag-uitwijken-of-melden.md`, `plekken-met-dezelfde-naam.md`.
- Bijgewerkt: `e2e-tests-met-playwright.md` (Geoman-tips; alleen de skill-afspraak open).
- Nieuw: `.todos/frontend/src/components/play-area/shadcn-tabs-select-slider.md`.

### Nog open
- `PLAYFIELD_DEFAULT_RADIUS_M` wordt nergens gebruikt.
- Afronding van 26,5 m: JS rondt naar boven (27), Python naar even (26).
- Nummerbadges rood in de lijst, blauw in de SVG.
- Doelen boven 20 na herhaald verversen (zie fase 2).
