# Sprint 2 – Verslag fase 3: Integratie

## Uitvoering
Eén subagent, sequentieel op `sprint/2-speelveld-kaart` (`6a8f192` → `1b511fa`), ±60 minuten. Commits `4a59bc4`, `c63e8c2`, `aeb818e`, `f516662`, `4b46a64`, `1b511fa`.

- Stap 3 en 4 gekoppeld, `fetch-osm` en de oude hulpartikelen opgeruimd, types opnieuw gegenereerd, fixtures tegen echte responses gecontroleerd en bijgewerkt.
- E2E stroom A (4 tests), drie keer groen; `npm run test` drie keer 309/309.
- Visuele vergelijking (`stap4-app-*.png` naast `map-html-brainstorm.png`): inhoudelijk gelijk. Bedoelde verschillen: masker op de veelhoek, cirkel bovenop, iconen i.p.v. emoji, app-thema. Klein: 27 m vs 26 m (afronding), "Water" zonder naam. Ontbreekt: voetregel met tellingen, gekleurde legendablokjes.

## Leider
Alle controles opnieuw gedraaid op `1b511fa`: groen. Screenshot zelf bekeken.

## Werkwijze
- **Goed:** de integratie vond met de fixture-vergelijking echte verschillen (`center_*`, `layer_counts`) die de tracks niet konden zien. Unittests drie keer gedraaid: geen flaky tests.
- **Minder goed:** het e2e-tekenen met Geoman kostte veel tijd (vaste pauzes, `autoPan`, overlays). `PlaceCreate.kind` ontbrak in het fundament omdat de soortkeuze in `06-schermen.md` niet in het bouwplan stond.
- **Voorstel:** een gedeelde Playwright-helper `drawPolygon`/`dragMarker` in `e2e/support/` (staat nu in de todo); bij mode 1 elke schermeis uit `06-schermen.md` naast de schema's leggen.
