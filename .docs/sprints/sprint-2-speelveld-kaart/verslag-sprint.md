# Sprint 2 – Speelveld-kaart (sprintverslag)

## Samenvatting
De beheerder maakt op `/speelveld` in vier stappen een game-map zoals in de brainstorm: grenzen, erf, doelen en kaart. Voor Meenscharweg 39 geeft de app dezelfde 10 doelen (afstand ±0,5 m, richting) als het prototype, en de kaart is inhoudelijk gelijk aan `map.html`.

## Opgeleverd
- Plak 4 Grenzen en basis: adres via PDOK (reserve Nominatim), versleepbare basis, veelhoek als harde grens, cirkel met straal en waarschuwingsmarge. Alembic is ingericht (`0001_baseline`, `0002_playfield_v2`), migraties draaien bij het opstarten.
- Plak 5 OSM-laag en doelen: "Voorstel maken" (`POST /play-area/map/refresh`, met reserveserver) vindt het basisgebouw en stelt ≤ 20 doelen voor binnen de veelhoek; doelen zijn te verslepen, hernoemen, van soort te veranderen en te verwijderen (OSM → komt niet terug).
- Plak 6 Erf intekenen: palet van 15 onderdelen op de PDOK-luchtfoto (val terug op OSM), verschuiven, vervormen, boomkroon met sleeprand.
- Plak 7 Game-map: `GET /play-area/map.svg` en `GET /play-area/playfield.json`, met legenda, doelenlijst en download.

## Uitproberen
1. `appcreator dev`, open http://localhost:5300/speelveld en log in.
2. Stap 1: zoek "Meenscharweg 39", teken de veelhoek, zet de straal op 50 en sla op.
3. Stap 2: kies "Boom" in het palet, klik op de luchtfoto, sleep de boom of zijn rand.
4. Stap 3: "Voorstel maken" (tot een minuut), hernoem doel 1, sleep een doel naar buiten de veelhoek: het springt terug met een melding.
5. Stap 4: bekijk de kaart en download `playfield.json`.

Bij het opstarten migreert de backend de bestaande database (sprint-1-data blijft staan).

## Controles
Op de sprintbranch: `pytest` 416 geslaagd / 3 overgeslagen (Postgres-migratietests zonder `TEST_DATABASE_URL`; met testdatabase 3/3 in fase 1), ruff schoon, lint en build schoon, `npm run test` drie keer 309/309, `npm run test:e2e` 4/4 (stroom A, ook 390 px en beide thema's).

## Documentatie
- Nieuw: `docs/onderdelen/game-map.md`, `docs/onderdelen/pdok.md`; hulp `erf-intekenen.md`, `doelen.md`, `game-map.md`.
- Bijgewerkt: `architectuur.md`, `beheer.md` (migraties), `configuratie.md`, `testen.md` (e2e), `onderdelen/speelveld.md`, `onderdelen/openstreetmap.md`, hulp `speelveld.md`.
- Verwijderd: hulp `plekken-ophalen.md`, `eigen-plekken.md` (opgegaan in `doelen.md`).

## Afwijkingen van het ontwerp
- Adres en basis mogen worden opgeslagen vóór de veelhoek.
- OSM-doelen die niet meer voorgesteld worden blijven staan; na herhaald verversen kunnen er meer dan 20 zijn.
- `PlaceCreate.kind` toegevoegd (soortkeuze bij een eigen doel).
- Masker op de veelhoek in plaats van de cirkel; lucide-iconen in plaats van emoji; geen voetregel met tellingen.
- Geen shadcn `Tabs`/`Select`/`Slider` (niet geïnstalleerd): reka-ui en native elementen.
- Kleine verschillen: nummerbadges rood in de lijst en blauw in de SVG; 26,5 m wordt 27 (JS) i.p.v. 26 (Python); `PLAYFIELD_DEFAULT_RADIUS_M` ongebruikt.

## Open vragen en todo's
- Opgelost: `http-fout-en-client-naar-gedeelde-plek`, `adresresultaten-dubbel-en-lang`, `overpass-traag-uitwijken-of-melden`, `plekken-met-dezelfde-naam`.
- Nieuw: `.todos/frontend/src/components/play-area/shadcn-tabs-select-slider.md`.
- Bijgewerkt: `.todos/frontend/e2e-tests-met-playwright.md`.
- Geen open vragen.

## Commits op main
Merge van `sprint/2-speelveld-kaart` naar `main` (`git log main --first-parent`); 40+ commits, zie de faseverslagen.

## Cijfers
- Fases: 3 (+ documentatie). Agents: 7 (fundament, 4 tracks, integratie, documentatie). Parallelle tracks: 4.
- Mergeconflicten: 0. Fixrondes na falende controles: 0.
- Handmatig door de leider: `pdok.md` + indexregel committen (track B mocht `docs/README.md` niet wijzigen). Door de gebruiker: besluit over de niet-gecommitte verhuizing van `.docs/brainstorm`.

## Evaluatie werkwijze
**Goed:** een sterk fundament met fixtures per schermtoestand liet vier tracks zonder overleg en zonder conflicten bouwen; `check_ownership.py` maakte de eigendomscontrole triviaal; de integratie vond met de fixture-vergelijking verschillen die de tracks niet konden zien; geen flaky tests.

**Minder goed:** getallen in het bouwplan waren niet nagerekend (70 × 70 m); de doc-hook botste met de eigendomslijsten; benodigde shadcn-componenten en `PlaceCreate.kind` ontbraken in het fundament; e2e-tekenen met Geoman kostte veel tijd; de gebruiker werkte tijdens de sprint in de hoofdmap.

**Verbetervoorstellen:**
1. **Doc-index in het fundament** (skill `sprint-plan`, mode 1/fundament + standaard subagentprompt): het fundament zet de indexregels van alle geplande docs in `docs/README.md`, en de prompt noemt de doc-hookregels (400 woorden, index, links). Waarom: track A en B liepen erop vast. Effect: tracks committen hun docs zelf.
2. **Shadcn-componenten en schermeisen in het fundament** (skill `sprint-plan`, mode 1): leg elke schermeis uit `06-schermen.md` naast de schema's en installeer de benodigde shadcn-componenten in het fundament. Waarom: `Tabs`/`Select`/`Slider` en `PlaceCreate.kind` ontbraken. Effect: minder tijdelijke oplossingen en todo's.
3. **Getallen narekenen bij voorbereiden** (skill `sprint-plan`, mode 1): getallen die op fixtures slaan laten controleren door een korte test of script. Waarom: 70 × 70 m sloot doelen uit. Effect: minder afwijkingen tijdens het bouwen.
4. **Dialect-neutrale migraties** (skill `database-architect`): `sa.func.now()` i.p.v. `text('now()')`. Waarom: e2e op SQLite faalde. Effect: migraties werken op Postgres en SQLite.
5. **Gedeelde Playwright-helpers** (`frontend/e2e/support/`): `drawPolygon`, `dragMarker`. Waarom: Geoman-tekenen kostte de integratie veel tijd. Effect: volgende e2e-specs sneller en stabieler.

**Doorgevoerd (keuze gebruiker):** voorstel 1, 2 en 3 in de skill `sprint-plan` en 4 in `database-architect` (`aa89785`); 5 als `frontend/e2e/support/map.ts` (`78c4098`). Geen voorstellen naar todo's.
