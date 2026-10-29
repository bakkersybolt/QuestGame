# Sprint 4 – fase 2: Tracks (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 2".

- **Modus:** parallel (3 tracks)
- **Periode:** 2026-10-29
- **Resultaat:** klaar

## Agents

### Track A – Firmware

- **Branch:** `sprint-4/fase-2-a`
- **Gebouwd:**
  - de modules `live_stream`, `time_sync`, `ota_link` en `boot_guard`, en de led-stand `Updating`;
  - `info` met `ip` en `reset_reason` (buffer 192 B);
  - het OTA-wachtwoord in NVS en in de tools;
  - `[env:ota]` met `scripts/ota_env.py`;
  - `docs/onderdelen/firmware.md`.
- **Tests toegevoegd:** `firmware/test/test_provisioning/` (3), en een test voor `ota_password` in `test_devtools.py`.
- **Controles:**
  - dev, prod en ota bouwen; dev 14,7 % flash;
  - native 13/13;
  - pytest (pre-commit) groen; ruff schoon.
- **Commits:** `de60a41`, `6842fd3`, `1c9d67b`, `eedeb83`
- **Afwijkingen van het bouwplan:**
  - `OTA_HOST` is verplicht, zonder standaardhost.
  - `ota_env.py` zet `UPLOAD_PORT` en `UPLOAD_FLAGS` zelf, zonder `${sysenv}`.
  - De rollback-timer telt alleen bij onafgebroken wifi.
  - Een EXT-reset wordt `power_on`.
- **Vastgelopen op:**
  - De lint-hook haalde imports weg die nog niet gebruikt werden.
  - Een OTA-build die parallel met de native tests draaide, duurde 7 minuten.

### Track B – Backend en simulator

- **Branch:** `sprint-4/fase-2-b`
- **Gebouwd:**
  - `live` naar de hub zonder opslag; `ip` en `reset_reason` uit `info`;
  - `device_acls` en `sync_device_roles` na elke verbinding;
  - de simulator met `ping`, `live` en `--rollback`;
  - `docs/onderdelen/koppeling.md`.
- **Tests toegevoegd:** `test_live.py` (4), `test_dynsec_sync.py` (10), `test_devices.py` (+10).
- **Controles:**
  - pytest 462 geslaagd; ruff schoon;
  - de simulator getest tegen de echte broker, met een eigen backend en database: ping 8 ms, 5 Hz gaf 15 berichten
    in 3 s.
- **Commits:** `65e83df`, `df8da54`, `9b90ca8`, `4a35656`
- **Afwijkingen van het bouwplan:**
  - De ACL's worden aangevuld bij elke (her)verbinding.
  - Een `live`-bericht wordt gevalideerd vóór het apparaat wordt opgezocht.
- **Vastgelopen op:** `test_migrations.py` verwachtte nog `0003`. Die fout kwam uit fase 1 en zat buiten de eigendom
  van track B.

### Track C – Frontend

- **Branch:** `sprint-4/fase-2-c`
- **Gebouwd:**
  - de tabs Overzicht en Live;
  - `DeviceInfoCard`, `LivePanel` en `LiveChart`;
  - het hulpartikel `live-en-bijwerken.md`.
- **Tests toegevoegd:** `LivePanel.spec.ts` (11), `DeviceDetailView.spec.ts` (+7).
- **Controles:**
  - lint en build geslaagd;
  - vitest 3× groen (364);
  - visueel gecontroleerd met Playwright op 390 en 1280 px, licht en donker.
- **Commits:** `83639d2`, `d49c333`
- **Afwijkingen van het bouwplan:** de vertaling voor `deep_sleep` was zelf gekozen.
- **Vastgelopen op:** `Array.prototype.at` bestaat niet in de TS-lib van het project (es2020).

## Leider

- **Mergen:** B (`45ddca3`) → C (`d3c72f3`) → A (`5e3ca47`), zonder conflicten. De ownership-check gaf bij alle drie
  0 bestanden buiten de eigendom.
- **Controles na mergen:** alles groen (zie de "Stand na fase 2").
- **Fixes:** de verwachte head in `test_migrations.py` (`3e08cf5`).
- **Voorgelegd aan de gebruiker:** niets.
- **Todo's:** geen nieuwe.
- **Open vragen:** geen nieuwe.

## Werkwijze

- **Ging goed:**
  - Drie tracks liepen zonder één conflict, dankzij het fundament: de contractfuncties, event-types en mocks lagen al
    vast.
  - Track B testte de simulator tegen de echte broker, met een eigen backend.
  - Track C controleerde de schermen visueel.
- **Ging minder:**
  - Migratietests worden stil overgeslagen zonder `TEST_DATABASE_URL`, in elke worktree en in de pre-commit-hook.
    Daardoor kwam een fout uit fase 1 pas in fase 2 aan het licht.
  - De shell-guard weigert heredocs, wat bij elke track wat tijd kostte.
- **Verbetervoorstel:**
  1. `test_migrations.py` leest `TEST_DATABASE_URL` ook uit `backend/.env`, of de pre-commit-hook exporteert hem.
  2. Gedeelde grafiek-testhulpen (`unovisStub`, `makeAckEvent`) en chart-tokens horen in het fundament van sprint 7.
  3. Bouwagents geen firmware-builds parallel laten draaien met andere `pio`-taken.
