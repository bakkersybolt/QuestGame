# Sprint 4 – fase 1: Fundament (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 1".

- **Modus:** sequentieel
- **Periode:** 2026-10-29
- **Resultaat:** klaar. De hardwaretest door de gebruiker (stop 1) staat nog open.

## Agents

### Fase-agent

- **Branch:** `sprint/4-communicatie` (in de hoofdmap)
- **Gebouwd:**
  - het bord (FireBeetle 2 ESP32-S3, 16 MB, `qio_opi`, USB-CDC) en `partitions_16MB.csv`;
  - het contract (`ping`, `live`, topic `live`, `info.ip`/`reset_reason`, `busy`) in JSON, C++ en Python;
  - migratie `0004_device_ip_reset_reason`;
  - `latency_ms`;
  - de frontend-types en testhulpen;
  - shadcn-vue `tabs` en `chart`.
- **Tests toegevoegd:**
  - 4 native tests (firmware);
  - uitbreidingen in `test_contract.py`;
  - `test_device_schemas.py`;
  - `deviceFixtures.spec.ts`.
- **Controles:**
  - pytest 436 geslaagd, 3 overgeslagen; ruff schoon;
  - lint en build geslaagd; vitest 342;
  - native 10/10; dev en prod compileren.
- **Commits:** `3b36478` (bord), `b5f6fc2` (contract), `7d256de` (migratie en schema's), `c210035` (tabs en chart),
  `7c18090` (frontend-types), `60632f5` (todo skills)
- **Afwijkingen van het bouwplan:**
  - `Info.reset_reason` is een `str` in plaats van een Literal. Zo maakt een onbekende reden het hele `info`-bericht
    niet ongeldig.
  - Het nieuwe testbestand `test_device_schemas.py` staat los, omdat `test_devices.py` van track B is.
- **Vastgelopen op:**
  - De gegenereerde chart-code van shadcn haalt de eigen eslint-regel `no-explicit-any` niet. Dat is met de hand
    gerepareerd.
  - Eén commit mislukte door een zsh-variabele met paden.

## Leider

- **Mergen:** niet nodig (sequentieel).
- **Controles na de fase:** alles opnieuw gedraaid op `60632f5`; groen.
- **Voorgelegd aan de gebruiker:**
  - De vraag of `appcreator flash` ook OTA kan. Het antwoord is ja, met `--env ota`.
  - Besluit: het OTA-wachtwoord wordt uit `.env` gelezen via een `extra_scripts`-script, zodat `export` niet nodig is.
- **Todo's:** nieuw `.todos/.claude/skills/skills-flash-indeling-firebeetle-bijwerken.md`.
- **Open vragen:** geen nieuwe.

## Werkwijze

- **Ging goed:**
  - De agent controleerde de led-pin in de variant van het framework in plaats van te gokken.
  - Hij vond een bug die track A anders pas op de hardware had gezien: de `info`-buffer van 96 B.
  - Hij bleef binnen de grenzen van de tracks.
- **Ging minder:**
  - shadcn-componenten voldoen niet aan de lintregels van het project, en dat kostte handwerk.
  - Het bouwplan ging ervan uit dat `${sysenv}` volstaat voor OTA. Pas bij een vraag van de gebruiker bleek dat
    `appcreator flash` geen `.env` leest.
- **Verbetervoorstel:**
  - Bij het voorbereiden van een hardware-sprint de commando's die de gebruiker gaat typen (`appcreator flash …`)
    naast de tooling leggen: leest het `.env`, welke flags heeft het? → meenemen in het sprintverslag.
  - Een eslint-override voor `components/ui/**` (gegenereerde code) overwegen.
