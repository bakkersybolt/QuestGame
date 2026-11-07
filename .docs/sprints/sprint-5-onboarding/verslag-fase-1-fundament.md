# Sprint 5 – fase 1: Fundament (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 1".

- **Modus:** sequentieel
- **Periode:** 2026-11-07, ± 30 minuten
- **Resultaat:** klaar

## Agents

### Fase-agent

- **Branch:** `sprint/5-onboarding`
- **Gebouwd:** contract (`mode`, `phrases`, `play_phrase`), broker-rechten en `publish_mode`, modellen en migratie
  `0006_onboarding`, rollen in cookie en dependencies, stubs voor alle nieuwe endpoints en helpers, frontend-store,
  guard, routes, lege views, fixtures, help- en docstubs, firmware 0.4.2 die `mode` logt, simulator die `mode` logt.
- **Tests toegevoegd:** `test_roles.py`, `test_device_mode.py`, `test_player_setup.py`, vijf `test_contract_*`,
  uitbreidingen van contract-, simulator-, migratie- en dynsec-tests, native contracttests.
- **Controles:** pytest 657 groen, ruff schoon, `test_contract.py` 33 groen, lint/build OK, `npm run test` 461 groen,
  `pio run -e dev/prod/ota` OK (RAM 18,3 %, flash 17,1 %), `pio test -e native` 33 groen.
- **Commits:** `335292e` contract, `cd50b6a` firmware, `61629c0` simulator, `376b689` modellen en migratie,
  `6f98ec4` broker en `publish_mode`, `36f29c0` rollen en stubs, `fcec231` frontend, `41ce504` docs, `a95e8e2` todo.
- **Afwijkingen van het bouwplan:** `publish_mode` krijgt de broker mee; `ensure_player` in `player_setup.py`;
  `buddy_element` nullable; `PlayerMessageRead` in plaats van `MessageRead`; drie endpoints geven 204; extra
  sluitcode 4403; extra helpcategorie `beheer`; `commands.cpp` minimaal aangeraakt (stub `play_phrase`).
- **Vastgelopen op:** niets. Rooktest op het bord geslaagd: `mode=low_energy` kwam binnen, ook na een herstart via een
  tweede OTA-upload.

## Leider

- **Mergen:** n.v.t. (sequentieel op de sprintbranch).
- **Controles na mergen:** `ruff check` schoon; werkboom schoon.
- **Voorgelegd aan de gebruiker:** bevestiging van stop 1.
- **Besluit:** foutteksten met "backend: …" geeft het scherm zelf door (zie Besluiten in het bouwplan).
- **Todo's:** opgelost `migratietests-zonder-omgevingsvariabele`; nieuw `retained-mode-wissen-bij-verwijderen`.
- **Open vragen:** geen.

## Werkwijze

- **Ging goed:** het fundament was groot (105 bestanden), maar kwam in één keer groen terug met een geslaagde
  rooktest. De check van de foutcodetabel tegen `useApiError` vond een echte tegenstrijdigheid vóór de tracks.
- **Ging minder:** een zelfgeschreven script om docstrings te herschikken brak ± 30 bestanden (± 20 minuten verlies).
  Het bouwplan zei niet hoe je het bord zonder USB herstart en wat de apparaat-id van het dev-bord is.
- **Verbetervoorstel:**
  1. In de skill `esp32-development`: de apparaat-id van het dev-bord en "herstarten = tweede OTA-upload" vastleggen.
  2. In de skill `sprint-plan` (foutcodetabel): bij "Wat de gebruiker ziet" alleen "frontend: …" toestaan zolang
     `useApiError` geen `detail` toont, zodat dit niet elke sprint opnieuw opduikt.
  3. Een `TEST_DATABASE_URL` in de hoofd-`backend/.env`, zodat de pre-commit-hook ook de Postgres-migratietests draait.
