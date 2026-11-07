# Sprint 5b – fase 3: Integratie (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder
"Stand na fase 3".

- **Modus:** sequentieel
- **Periode:** 2026-11-07
- **Resultaat:** klaar, op de hardwarestop na

## Agents

### Fase-agent

- **Branch:** `sprint/5b-kompas`
- **Gebouwd:** kompas publiceren bij koppelen (`auth.py`), servicefuncties `setCompass`/`giveTestQuest`/
  `stopTestQuest`, types opnieuw gegenereerd, `frontend/e2e/compass.spec.ts`, ontwerp `03`/`04`/`05`/`06`/`08`, open
  vraag aangevuld, todo live-stream-array, `watch_device.py compass`.
- **Tests toegevoegd:** koppel-test in `test_test_quest.py`, 6 gevallen in `test_watch_device.py`,
  `services/__tests__/compass.spec.ts` (4), e2e `compass.spec.ts` (6).
- **Controles:** op `5fb367e` pytest 883, ruff, lint, `vue-tsc --build --force`, build, vitest 591, e2e 25/25 (twee
  keer, niets wisselend).
- **Commits:** `1d4ad0e`, `9d437e5`, `b5c9bb9`, `e0287ba`, `8ee87a5`, `989cfbc`, `d656d4e`, `5fb367e`.
- **Dev-bord:** de dev-backend van de gebruiker draaide met `--reload` al op de sprintbranch, dus de dynsec-regel was
  actief. Het bord las retained `north`, `target` en `off`; staat weer op `off`.
- **Afwijkingen:** de kaartspec mockt `@/services/api` (conventie), niet de services. Fixtures hoefden niet te
  veranderen.
- **Vastgelopen op:** `POST /devices` geeft zonder broker 503, dus het apparaat moest voor het vergelijken met SQL in de
  testdatabase; de plaatssoort `pond` bestaat niet (één mislukte e2e-run).

## Leider

- **Mergen:** niet nodig (sequentieel).
- **Controles:** HEAD = testcommit `5fb367e`, werkmap schoon.
- **Voorgelegd aan de gebruiker:** de hardwarestop (checklist herzien in het bouwplan).
- **Todo's:** nieuw `.todos/firmware/src/live-stream-array-vergroten.md`.
- **Open vragen:** `kompas-op-communicator.md` aangevuld, blijft open.

## Werkwijze

- **Ging goed:** `watch_device.py compass` maakte het mogelijk om het lezen van retained berichten op het echte bord te
  controleren voordat de gebruiker de hardwarestop doet.
- **Ging minder:**
  - De dev-backend van de gebruiker draait met `--reload` vanuit de hoofdmap en liep daardoor automatisch mee met de
    sprintbranch (inclusief nieuwe ACL's). Handig nu, maar het betekent ook dat elke sprintwijziging direct in de
    dev-omgeving van de gebruiker belandt.
  - Fixtures vergelijken met echte antwoorden ging via een los script.
  - De volgorde van de e2e-flows hangt af van alfabetische bestandsnamen.
- **Verbetervoorstellen:**
  1. Een herbruikbaar `tools/api_snapshot.py` dat de antwoorden van nieuwe endpoints tegen een testbackend dumpt voor
     de fixturecontrole.
  2. De todo `specs-onafhankelijk-maken.md` oppakken: elke flow-spec een eigen begintoestand.
