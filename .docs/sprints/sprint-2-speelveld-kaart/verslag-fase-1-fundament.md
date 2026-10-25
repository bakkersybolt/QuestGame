# Sprint 2 – Verslag fase 1: Fundament

## Uitvoering
- Eén subagent, sequentieel, direct op `sprint/2-speelveld-kaart` (start `02fc229`, eind `71f0250`), ±39 minuten.
- Commits: `a4c0f39` (HTTP-helpers, config), `b579f5e` (modellen, schema's, rekenkern, bouwers, fixtures), `6a69352` (stubs + contracttests), `29923ff` (Alembic), `f19e8a2` (fixture-transport), `f1b24bb` (frontend types/services/fixtures/meldingen), `71f0250` (Playwright).
- Migraties getest op `questgame_fundament_test`, vanaf leeg en vanaf een echt sprint-1-schema met data: `alembic check` zonder verschillen, data bleef staan.

## Controles (leider, na de fase)
- `pytest` 325 geslaagd / 3 overgeslagen, ruff schoon, frontend lint/build schoon, `npm run test` 218/218. De agent draaide ook `npm run test:e2e` (1/1).

## Afwijkingen
Zie "Besluiten (herzien in fase 1)" in het bouwplan: grotere `meenscharweg_polygon()`, `schemas/geojson.py`, `base_building_found` in `map_layers`, het `Playfield`-formaat, validatie al in de schema's, nieuwe volgorde van `places`. Buiten de eigendomslijst: `lib/places.ts` (anders compileerde de build niet).

## Werkwijze
- **Goed:** de agent controleerde de bouwplanaanname (70 × 70 m) tegen de fixture met een test en week gemotiveerd af; migraties zijn echt getest vanaf het oude schema.
- **Minder goed:** de bouwplanwaarde 70 × 70 m was niet nagerekend bij het voorbereiden; "found" bij de basis was ongedefinieerd. Autogenerate maakte een Postgres-only default (`text('now()')`), pas zichtbaar via e2e op SQLite.
- **Wrijving:** zsh splitst `$F` niet; de regellengte-hook (110) sloeg vaak aan op docstrings.
- **Voorstel:** bij het voorbereiden (mode 1) getallen uit het bouwplan die op fixtures slaan laten narekenen door een korte check; in `database-architect` noemen dat server-defaults dialect-neutraal moeten zijn (`sa.func.now()`).
