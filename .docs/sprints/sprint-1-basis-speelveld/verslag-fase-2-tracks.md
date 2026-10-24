# Sprint 1 – fase 2: Uitstraling, speelveld-backend en -scherm (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder
"Stand na fase 2".

- **Modus:** parallel (3 tracks, elk in een eigen worktree vanaf `417d678`)
- **Periode:** 2026-10-24; A ca. 7 min, C ca. 11 min, B ca. 12 min (agents)
- **Resultaat:** klaar

## Agents

### Track A – Backend speelveld

- **Branch:** `sprint-1/fase-2-a`
- **Gebouwd:** `services/geometry.py`, `geocoding.py`, `osm_places.py`, `play_area.py`; de zeven endpoints in
  `endpoints/play_area.py`.
- **Tests toegevoegd:** `test_geometry.py` (15), `test_geocoding.py` (13), `test_osm_places.py` (24),
  `test_play_area.py` (26), `test_places.py` (35); `test_contract_play_area.py` omgezet (17). Elke rij uit de
  foutcodetabel gedekt; een autouse-fixture laat een test falen bij een onverwacht verzoek naar buiten.
- **Controles:** `pytest` 220 passed, `ruff check`/`format --check` groen; met de hand op Postgres (8201)
  GET/PUT/POST/PATCH/DELETE. Laatste run op `b9fe62f`.
- **Commits:** `ba7a9e2`, `d5bba22`, `b9fe62f`.
- **Eigendom:** 11 gewijzigd, 0 erbuiten.
- **Afwijkingen:** `ExternalServiceError` en `get_http_client` in `geocoding.py` (gedeelde bestanden waren niet van
  A); Overpass-time-out 30 s; PUT-422 met de reden in `detail`; aanzetten zonder grens geeft 422.
- **Vastgelopen op:** pytest/ruff vanuit de worktree-root (`--rootdir=backend -c backend/pyproject.toml`);
  symlinks `.venv`/`node_modules` verschijnen als untracked; geen gedeelde fixture om `get_http_client` te
  overschrijven.

### Track B – Uitstraling, navigatie en inloggen

- **Branch:** `sprint-1/fase-2-b`
- **Gebouwd:** tokens licht en donker (+ element-, highlight- en on-tokens), Cinzel/Nunito, inline-script tegen
  witte flits, `useTheme.ts`, `AppHeader`/`AdminMenu`/`MobileMenu`/`useNavigation`, `LoginView`, `AdventureView`,
  `src/design/`, `design-guard.json`, `design-rules.md`, hulpartikelen in `aan-de-slag/`. `HomeView` weg.
- **Tests toegevoegd:** `useTheme.spec.ts` (5), `AppHeader.spec.ts` (9), `LoginView.spec.ts` (7),
  `AdventureView.spec.ts` (1), `design.spec.ts` (+1).
- **Controles:** lint, build groen; `npm run test` 142 passed op `e82b998`. Contrast per paar gemeten (alles
  ≥ 4,5:1, laagste 5,2). Schermen met headless Chrome (playwright-core in de scratchpad) tegen een testbackend op
  8202: 390 en 1280 px, beide thema's, geen horizontale overflow.
- **Commits:** `96f91a1`, `91ad4d0`, `69c642d`, `30b8b31`, `6913fcd`, `e82b998`.
- **Eigendom:** 26 gewijzigd, 1 erbuiten: de open vraag in `.docs/open-vragen/` (toegestaan).
- **Afwijkingen:** nachtblauwe tekst op rood in het donkere thema; `success` in licht donker goud; extra tokens;
  een eigen `useTheme` op `useStorage` i.p.v. `useDark`; paletregel in `design-guard.json`.
- **Vastgelopen op:** de twee contrasteisen voor primary in het donkere thema; de skill `design-system` vraagt
  bestanden bij te werken die niet van B waren; reka-dropdown opent in jsdom niet op `pointerdown`.

### Track C – Scherm #5 Speelveld

- **Branch:** `sprint-1/fase-2-c`
- **Gebouwd:** `services/playArea.ts`, `lib/places.ts`, `composables/usePlayArea.ts`, `PlayAreaMap.vue`,
  `PlaceList.vue`, `AddressSearch.vue`, `PlaceNameDialog.vue`, `AddPlaceDialog.vue`, `PlayAreaView.vue`,
  `speelveld/speelveld.md`.
- **Tests toegevoegd:** 60 (`places.spec.ts` 8, `playArea.spec.ts` 5, `usePlayArea.spec.ts` 11,
  `PlayAreaView.spec.ts` 23, `AddressSearch.spec.ts` 4, `PlayAreaMap.spec.ts` 3).
- **Controles:** lint, build groen (chunkwaarschuwing opgelost met een async `PlayAreaMap`); `npm run test` 175
  passed op `2e1bd40`.
- **Commits:** `ef871ee`, `adddeea`, `fa43e7a`, `2e1bd40`.
- **Eigendom:** 16 gewijzigd, 0 erbuiten.
- **Afwijkingen:** extra `PlaceNameDialog.vue`; hernoemen via een dialoog; knoppen uit zonder grens; een toast
  "Geen nieuwe plekken gevonden" als er al plekken zijn.
- **Vastgelopen op:** `defineAsyncComponent` met `vi.mock` (gebruik `.then((m) => m.default)`);
  `AlertDialogAction` sluit vóór de eigen `@click`; `:class` op de Leaflet-container overschrijft Leaflet-klassen.
  Niet in een browser bekeken.

## Leider

- **Mergen:** in volgorde van binnenkomst, elk met `--no-ff`: A (`3ccd893`, daarna `pytest` 220 + `ruff`), C
  (`113e2cf`, daarna lint/build/test 175 en `pytest` 220), B (`b3924e6`, daarna lint/build/test 196 en `pytest`
  220 + `ruff`). Geen conflicten.
- **Controles na mergen:** alles groen.
- **Opruimen:** track B liet een testbackend op 8202 draaien (database al weg); gestopt met `kill -9`. De
  worktree van B stond nog op slot en is met `git worktree remove -f -f` verwijderd.
- **Voorgelegd aan de gebruiker:** niets blokkerends. De open vraag over de tekstkleur op rood komt in het
  sprintverslag.
- **Todo's:** nieuw `.todos/backend/app/services/http-fout-en-client-naar-gedeelde-plek.md`,
  `.todos/frontend/src/assistant-names-opruimen.md`,
  `.todos/.claude/skills/vue-shadcn/donker-thema-en-lettertypen-bijwerken.md`.
- **Open vragen:** nieuw `.docs/open-vragen/tekstkleur-op-vuurrood-donker-thema.md`.

## Werkwijze

- **Ging goed:** geen conflicten en geen eigendomsschendingen; `check_ownership.py` gaf voor elke track direct
  uitsluitsel. De fixtures uit het fundament lieten C bouwen zonder backend. Het leiderbesluit over foutmeldingen
  werd door B en C op dezelfde manier toegepast.
- **Ging minder:**
  - Track B liet een backendproces achter; de worktree bleef daardoor op slot.
  - De contrasteis was in het donkere thema met de startwaarden uit het ontwerp niet haalbaar. Dat werd pas in de
    track ontdekt.
  - De skill `design-system` vraagt bestanden bij te werken (`design-guard.spec.ts`, `07-…md`) die in het bouwplan
    niet aan track B waren gegeven.
  - Geen headless browser in het project: B installeerde playwright-core zelf; C keek niet in een browser.
- **Verbetervoorstellen:**
  1. In de subagent-prompt van de skill `sprint-plan`: "Stop elk proces dat je start voordat je rapporteert, en
     noem de PID's in je rapport."
  2. In mode 1 van `sprint-plan`: bij een uitstralingstrack de contrastwaarden van de startkleuren vooraf laten
     berekenen, en de bestanden die de skill `design-system` wijzigt in het eigendom van die track opnemen.
  3. In de werkafspraken: pytest/ruff vanuit de worktree-root met `--rootdir=backend -c backend/pyproject.toml`, en
     `.venv`/`node_modules` zonder slash in `.gitignore`, zodat symlinks genegeerd worden.
  4. Playwright in het project (todo `.todos/frontend/e2e-tests-met-playwright.md`), zodat elke frontendtrack
     schermen kan bekijken.
