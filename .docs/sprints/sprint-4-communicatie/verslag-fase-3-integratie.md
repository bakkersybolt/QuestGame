# Sprint 4 – fase 3: Integratie (verslag)

Wat er in deze fase gebeurde. De stand staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 3".

- **Modus:** sequentieel
- **Periode:** 2026-10-29
- **Resultaat:** klaar, inclusief de hardwaretest door de gebruiker (stop 2)

## Agents

### Fase-agent

- **Branch:** `sprint/4-communicatie` (in de hoofdmap)
- **Gebouwd:**
  - De fixtures zijn vergeleken met echte events. Het enige verschil was het formaat van `at`.
  - E2E met de echte simulator en broker: `devices-live.spec.ts` en `support/simulator.ts`.
  - `--clear-retained` in de simulator.
  - De docs `beheer.md`, `configuratie.md` en `testen.md`.
  - Het ontwerp: 03, 04, 06 en 08.
  - Een todo afgesloten.
- **Tests toegevoegd:** `devices-live.spec.ts` (6), `test_simulator.py` (1).
- **Controles:** zie de "Stand na fase 3". Eén eerdere e2e-run had een time-out in `play-area.spec.ts`, terwijl
  tegelijk de pre-commit-hook draaide; de runs daarna waren groen.
- **Commits:** `9c839fa`, `b1e9ed9`, `96aa292`, `5c660d1`, `247ad80`
- **Afwijkingen van het bouwplan:**
  - De foutcodetabel zei dat de gebruiker bij 404 en 503 de `detail` ziet. De frontend toont bewust eigen teksten; de
    tabel is herzien.
  - 503, `invalid_args` op het apparaat en `busy` staan niet in de e2e; de pytest dekt ze.
- **Vastgelopen op:**
  - een verkeerde testid;
  - `page.route` ving ook de GET;
  - de simulator stopt niet op `kill -INT` vanuit een niet-interactieve shell.

## Leider

- **Tijdens de fase:**
  - Twee fixes na meldingen van de gebruiker bij stop 2: `b964336` (de USB-buffer) en `fb9510b` (het wachtwoord in
    de uitvoer van espota).
  - De agent kreeg twee berichten: over de verschoven HEAD, en over de ruis van `e2e-sim` op de gedeelde broker.
- **Stop 2 (gebruiker):**
  - Het instellen faalde eerst door de buffer van 256 B.
  - De gebruiker drukte per ongeluk op "Nieuw wachtwoord", waarna de broker de controller weigerde. Opnieuw instellen
    loste dat op.
  - De OTA faalde eerst met "Host not found": macOS weigerde verkeer naar het LAN zonder toestemming voor "Lokaal
    netwerk".
  - Het OTA-wachtwoord stond in de debuguitvoer van espota. De gebruiker koos een nieuw wachtwoord en stelde het bord
    opnieuw in; OTA werkt daarmee (bevestigd).
  - Daarna werkte alles: live, ping, OTA en rollback.
  - De ontbrekende controllerlogs kwamen doordat `./dev.sh` gestart was in plaats van `appcreator dev`.
- **Todo's:** nieuw `eigen-broker-voor-e2e.md`; opgelost `hardware-onderdelen-kiezen.md`.
- **Open vragen:** geen nieuwe.

## Werkwijze

- **Ging goed:**
  - De e2e draait nu met de echte simulator en broker, en ruimt zichzelf op.
  - Elke fout bij stop 2 werd door de leider binnen enkele minuten gevonden en gerepareerd, met de broncode van
    esp-mqtt, de broker-logs en de database als bewijs.
- **Ging minder:**
  - Drie hardwareproblemen waren alleen op het echte bord te zien: de USB-buffer, het certificaat (fase 1) en macOS
    Lokaal netwerk.
  - Het wachtwoord lekte via een tool van derden.
  - E2E en de pre-commit-hook naast elkaar gaven een flaky time-out.
- **Verbetervoorstellen** (→ sprintverslag):
  - een native test die het langste instelbericht naast de USB-buffer legt;
  - een bereikbaarheidscheck in `ota_env.py` (poort 3232) met een duidelijke melding over "Lokaal netwerk";
  - "commit pas na de e2e" in de werkafspraken;
  - een bevestiging bij "Nieuw wachtwoord".
