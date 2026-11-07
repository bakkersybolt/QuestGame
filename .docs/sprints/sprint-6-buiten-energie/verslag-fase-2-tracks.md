# Sprint 6 – fase 2: Tracks (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 2".

- **Modus:** parallel (5 tracks)
- **Periode:** 2026-11-07, ~20 minuten (B 11, D 12, E 14, A 18, C 20)
- **Resultaat:** klaar; firmware niet op hardware getest (dev-bord offline)

## Agents

### Track A – Backend: log ontvangen en rondjes

- **Branch:** `sprint-6/fase-2-a`
- **Gebouwd:** `log_sync.py`, `outings.py`, `outdoor_score.py`, `weather.py`, de drie endpoints, handler en
  idle-loop, `docs/onderdelen/rondjes.md` en `logboek.md`.
- **Tests toegevoegd:** `test_outdoor_score.py`, `test_weather.py`, `test_outings.py`, `test_log_sync.py`,
  `test_handlers_log_chunk.py`, `test_contract_outings.py` (501 → succes- en foutgevallen).
- **Controles:** pytest 1164 groen op `46d2bbb`, ruff groen.
- **Commits:** `c2039df`, `bd27c26`, `46d2bbb`, `0144b3f`.
- **Afwijkingen van het bouwplan:** Open-Meteo-fouten getest met `httpx.MockTransport` (`respx` zit niet in de venv);
  `handle_device_message` kreeg het optionele argument `iot`; eigen sluitregel bij stilte (10 min).
- **Vastgelopen op:** niets. Kreeg tijdens het werk twee berichten van de leider (telling van B, `quest_id`-regel).

### Track B – Backend: beoordelen, energie en eerste contact

- **Branch:** `sprint-6/fase-2-b`
- **Gebouwd:** `evaluation.py`, `first_contact.py`, `console.py` (`sync`, `series`, `fully_charged`),
  `docs/onderdelen/onboarding.md`.
- **Tests toegevoegd:** `test_evaluation.py` (43), `test_first_contact.py` (11), +12 in `test_console.py`, +1 in
  `test_contract_console.py`.
- **Controles:** pytest 1111 groen op `b1e944a`, ruff groen.
- **Commits:** `005bc1a`, `fb0d9a2`, `b1e944a`.
- **Afwijkingen van het bouwplan:** vervolg bij `be_outside` minimaal 5 minuten; afronding half naar boven.
- **Vastgelopen op:** een import-cyclus (`handlers → log_sync → outings → evaluation → iot.service`), opgelost met
  imports in de functie.

### Track C – Firmware 0.7.0

- **Branch:** `sprint-6/fase-2-c`
- **Gebouwd:** `flash_fs`, `log_store`, `log_sync`, `lib/activity`, `lib/log_format`, ack-wachtrij in `mqtt_link`,
  `signal` op de ring, dubbele commando-id's, batterijregels, versie 0.7.0, `docs/onderdelen/firmware.md`.
- **Tests toegevoegd:** `test_activity` (5), `test_log_format` (9, tegen `afternoon.json`), `test_head` (+3).
- **Controles:** dev/prod/ota groen, native 115/115, `test_contract.py` 76, `test_docs.py` 67.
- **Commits:** `4a22fe7`, `ace4fed`, `daa8756`, `09fcc30`, `9071f1b`.
- **Afwijkingen van het bouwplan:** `fs` → `flash_fs` (naambotsing met `FS.h` op macOS); voorrang
  kalibratie/uitlijnen bijgehouden in `commands.cpp` omdat `compass.h` geen getter heeft.
- **Vastgelopen op:** OTA onmogelijk, het dev-bord `firebeetle` was offline; heap na verbinden niet gemeten.

### Track D – Simulator

- **Branch:** `sprint-6/fase-2-d`
- **Gebouwd:** `tools/sim_scenarios.py` (scenario's, `ChunkStore`, `LogSender`, `retime`), nieuwe opties in
  `simulate_device.py`, `tools/README.md`.
- **Tests toegevoegd:** `test_sim_scenarios.py` (27), +13 in `test_simulator.py`.
- **Controles:** pytest 1084 groen op `7954665`, ruff groen; smoketest met echte broker en eigen backend.
- **Commits:** `43ebd79`, `7954665`, `464ff85`.
- **Afwijkingen van het bouwplan:** na `--drop-after` worden latere stappen van een meerstappenscenario niet gespeeld.
- **Vastgelopen op:** niets. Vond een fout in `--drop-after` tijdens de smoketest en signaleerde het
  `quest_id`-risico voor track A.

### Track E – Frontend

- **Branch:** `sprint-6/fase-2-e`
- **Gebouwd:** #6, #7 met tijdlijn, de vijf nieuwe standen van #2, `useDeviceStream` met `onOuting` en `status`,
  link op #9, help-artikelen.
- **Tests toegevoegd:** `OutingsView.spec.ts` (7), `OutingView.spec.ts` (11), `outingDisplay.spec.ts` (7), +3
  `useDeviceStream`, +1 `DeviceDetailView`, +6 `ConsoleView`; e2e-kopieën en 4 tests in `player-screens.spec.ts`.
- **Controles:** lint, build, test (654) groen op `49b2079`.
- **Commits:** `519066b`, `73f0df0`, `49b2079`.
- **Afwijkingen van het bouwplan:** tekst "Log komt binnen…" op #2; geen screenshots gemaakt.
- **Vastgelopen op:** niets.

## Leider

- **Mergen:** A → B (pytest 1231, ruff groen) → D (pytest 1271) → E (lint/build/test 654) → C (dev/prod/ota, native
  115, pytest 1271). Geen conflicten. A, B, D, E zijn gemerged terwijl C nog liep.
- **Controles na mergen:** alles groen. Eigendomscheck schoon voor A, B, D, E; C meldde `flash_fs.{h,cpp}` buiten de
  lijst, geaccepteerd (zelfde onderdeel, andere naam).
- **Tijdens de fase:** twee berichten naar track A (telling van B; `quest_id` bij een log met tijden in het verleden,
  na een waarschuwing van D).
- **Voorgelegd aan de gebruiker:** niets.
- **Todo's:** geen nieuwe. **Open vragen:** geen.

## Werkwijze

- **Ging goed:** de gedeelde fixtures met `expected.json` maakten dat A, B, C en D zonder elkaar dezelfde getallen
  gebruikten; geen enkel mergeconflict. Een track die vroeg klaar was (D) vond een risico in een track die nog liep
  (A), en de leider kon het via een bericht nog op tijd doorgeven.
- **Ging minder:**
  - Het dev-bord was offline, waardoor de OTA-controle van track C wegviel. Niemand controleerde vooraf of het bord
    aan stond.
  - Drie tracks meldden dat de formatter-hook imports weghaalt die in een losse Edit nog niet gebruikt worden.
  - Uvicorn vanuit de root van een worktree laadt `backend/.env` niet (D).
  - `fs.h` botst op macOS met `FS.h`; pas bij bouwen zichtbaar.
  - E meldt dat de pre-commit-hook bij frontendwijzigingen niet de hele frontendsuite draait.
- **Verbetervoorstellen** → meenemen in het sprintverslag:
  1. Leider controleert vóór de start van een firmwaretrack of het dev-bord online is (`GET /devices`) en vraagt de
     gebruiker het aan te zetten.
  2. Werkafspraak "voeg een import toe in dezelfde Edit als de code die hem gebruikt".
  3. Werkafspraak voor een testbackend vanuit de root van een worktree:
     `DATABASE_URL=… DEBUG=true backend/.venv/bin/uvicorn app.main:app --app-dir backend --port <poort>`.
  4. `check_ownership.py` laten waarschuwen voor nieuwe bestandsnamen in `firmware/src/` die zonder hoofdletters
     botsen met een framework-header.
