# Sprint 5b – fase 1: Fundament (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder
"Stand na fase 1".

- **Modus:** sequentieel
- **Periode:** 2026-11-07
- **Resultaat:** klaar

## Agents

### Fase-agent

- **Branch:** `sprint/5b-kompas`
- **Gebouwd:** contract (topic `compass`, `compass_modes`, `compass_radius_m`, commando `calibrate_compass`, metingen
  `target_distance_m`/`target_bearing_deg`), ACL's, migratie `0007_compass`, `CANCELLED`/`TEST`/`GO_TO_PLACE`,
  schema's, `services/compass.py` met `device_read`, drie stubs, factories, shadcn `select`, types, fixtures, doc-stub.
- **Tests toegevoegd:** `test_compass.py` (9), `test_contract_compass.py`, uitbreidingen in `test_contract.py`,
  `test_roles.py`, `test_dynsec_sync.py`, `test_migrations.py`, `test_player_setup.py`; firmware
  `test_parse_compass`, `test_parse_calibrate_compass`; frontend `compassFixtures.spec.ts`.
- **Controles:** op `4bb438b` pytest 817 groen, ruff schoon, lint/build groen, vitest 558 groen, `pio run -e dev`
  (flash 17,7 %), `pio test -e native` 48/48.
- **Commits:** `0ae1a71` contract, `fb02d62` model/migratie, `123d691` schema's/stubs, `02509be` select, `0461a95`
  types/fixtures, `4bb438b` doc-stub.
- **Afwijkingen van het bouwplan:**
  - Geen generator voor het contract; met de hand bijgewerkt.
  - `select` via `frontend/scripts/shadcn-add.sh` (rule), niet `npx shadcn-vue add`.
  - Extra contractveld `compass_radius_m`.
  - Bestanden buiten de lijst met gedeelde bestanden aangepast voor het nieuwe verplichte veld: `frontend/src/types/
    device.ts`, `player.ts`, een paar bestaande backendtests. In het fundament toegestaan.
  - Fixture-doel is plek 4 "de grote eik" (sluit aan op de `places`-fixture); de backendfactory gebruikt "Schuur".
- **Vastgelopen op:** niets.

## Leider

- **Mergen:** niet nodig (sequentieel op de sprintbranch).
- **Controles na mergen:** HEAD = testcommit `4bb438b`, werkmap schoon.
- **Voorgelegd aan de gebruiker:** niets.
- **Todo's:** geen. **Open vragen:** geen.
- Foutcodetabel herzien: twee rijen zeiden "backend-`detail`", maar `useApiError` toont `detail` nooit; nu
  frontendtekst via `messages`.

## Werkwijze

- **Ging goed:** de agent controleerde de foutcodetabel tegen `useApiError` en vond twee rijen die niet konden kloppen.
- **Ging minder:**
  - Het bouwplan noemde een contractgenerator die niet bestaat; zoeken kostte tijd.
  - Het bouwplan schreef `npx shadcn-vue add` voor, terwijl de rule het script verplicht.
  - `vue-tsc --build` (incrementeel, in `npm run lint`) miste een echte typefout na het verplicht maken van
    `Device.compass`; pas `--force` vond hem.
- **Verbetervoorstellen:**
  1. Na het genereren van types `npx vue-tsc --build --force` draaien (of een script `typecheck:clean`): de
     incrementele build miste een fout.
  2. Foutcodetabel in het bouwplan-template in termen van `messages`/generieke tekst, nooit "backend-`detail`".
  3. Contractwerk in bouwplannen omschrijven als "met de hand, skill `device-koppeling`", of een kleine generator
     bouwen.
