# Sprint 6 – fase 1: Fundament (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 1".

- **Modus:** sequentieel
- **Periode:** 2026-11-07, ~25 minuten
- **Resultaat:** klaar

## Agents

### Fase-agent

- **Branch:** `sprint/6-buiten-energie`
- **Gebouwd:** contract (`log_chunk`, `log_chunk_ack`, `signal`, `storage_full`, logsleutels) in json, backend en
  firmware; dynsec-rechten; `watch_device.py` (`ack`, `signal`, compacte stukken); modellen en migratie
  `0008_outings`; instellingen; reeks en vaste berichten in `quest_catalog.py`; `send_device_command`; schema's en
  stubs voor `/outings`; voorbeeldlog met generator en `expected.json`; shadcn `table`, types, services, routes,
  lege views, help-concepten, fixtures en unovis-stub in de frontend; docs-stubs.
- **Tests toegevoegd:** o.a. `test_contract.py` (uitgebreid), `test_watch_device.py`, migratietests,
  `test_quest_catalog.py`, `test_contract_outings.py`, `test_log_chunk_fixtures.py`, fixture-spec in de frontend,
  native contracttests.
- **Controles:** pytest 1044 groen; ruff groen; frontend lint/build/test (619) groen; firmware dev/prod/ota groen,
  native 98/98; flash 18,1 %, RAM 19,3 %.
- **Commits:** `0ab661f`, `728cfdf`, `9089e92`, `692f6c2`, `11d4250`, `d856784`, `657addc`, `12aaf54`, `4fbceb8`.
- **Afwijkingen van het bouwplan:** `Outing.log_session_id` en `OutingMeasurement.weather_used` erbij; geen
  `created_at` op `log_chunks`; extra fixture `one_run` en videotemplate `onboarding_first_contact_video`;
  `tools/README.md` overgelaten aan track D.
- **Vastgelopen op:** een gat van 3–4 binnenminuten viel tussen de rondjesregels; advies overgenomen door de leider.

## Leider

- **Mergen:** niet nodig (sequentieel op de sprintbranch).
- **Controles na mergen:** de agent draaide alle controles op de eindstand `4fbceb8`; werkmap schoon.
- **Voorgelegd aan de gebruiker:** niets. Het gat van 3–4 minuten is als leidersbesluit in het bouwplan gezet.
- **Todo's:** `grafiek-testhulpen-in-fundament` deels afgerond.
- **Open vragen:** geen.

## Werkwijze

- **Ging goed:** de fixtures worden door een test opnieuw uitgerekend tegen de regels uit het bouwplan, zodat
  tracks A, B en D tegen gecontroleerde getallen bouwen. Het fundament gaf exacte signaturen door voor de tracks.
- **Ging minder:** `backend/.env` zet `TEST_DATABASE_URL` op `questgame_test`; een agent die vergeet een eigen
  variabele te zetten, draait de pre-commit-hook stilletjes op de testdatabase van de gebruiker. Een herschrijving
  van `messages.json` met `json.dump` gaf een diff van 400 regels (teruggedraaid).
- **Verbetervoorstel:** de pre-commit-hook laten weigeren als een agent-worktree de standaard `questgame_test`
  gebruikt, of de skill `sprint-plan` een vaste `export TEST_DATABASE_URL=…` in de subagent-prompt laten zetten.
  → meenemen in het sprintverslag
