---
aangemaakt: 2026-10-24
bron: gebruiker
prioriteit: middel
bestanden:
  - frontend/package.json
  - .claude/skills/sprint-plan/SKILL.md
---

# E2E-tests met Playwright opzetten

## Wat

Zet Playwright op in `frontend/` (bijv. `frontend/e2e/`), met een backend en een frontend op de e2e-poorten
8210/5310 en een eigen testdatabase. Voeg een script `npm run test:e2e` toe, en een eerste scenario voor stroom A
(inloggen → grens tekenen → plekken ophalen) waarin Overpass en Nominatim gemockt zijn.

## Waarom

In sprint 1 (`.docs/sprints/sprint-1-basis-speelveld/bouwplan.md`) is er geen e2e-opzet. De integratiefase test
de stromen daardoor alleen via een backend-flowtest en een handmatige klikronde. Met Playwright kan een agent
de stromen zelf in een echte browser doorlopen, ook op 390 px en in beide thema's.

## Aanpak

Bij voorkeur vóór of in sprint 2, zodat de schermen van stroom B meteen e2e-tests krijgen. Leg in de werkafspraken
van het bouwplan vast hoe e2e draait.

## Stand na sprint 2, fase 1

De opzet staat er: `frontend/playwright.config.ts`, `frontend/e2e/support/mocks.ts`, `npm run test:e2e` en de
rooktest `e2e/play-area.smoke.spec.ts`. De backend draait op SQLite met `EXTERNAL_FIXTURES_DIR`. Nog open: het
scenario voor stroom A (fase 3 van sprint 2) en de werkafspraak in de skill `sprint-plan`. Daarna kan deze todo weg.

## Ervaring uit sprint 1, fase 3

De integratie-agent liep stroom A met `playwright-core` (1.48.2, in de scratchpad) en de geïnstalleerde Google
Chrome (`executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'`). Dat werkte zonder het
downloaden van browsers. Valkuilen voor een scenario:

- Tekenen met Geoman: klik `.leaflet-pm-icon-polygon`, klik de hoeken met `page.mouse.click`, en sluit met een
  klik op het eerste punt. Wacht na het kiezen van een adres ruim 3 s (de `flyTo`); met 2,5 s mislukte het tekenen.
- Na het opslaan verdwijnt de melding "Teken eerst je speelveld" en schuift de kaart omhoog. Bepaal de
  `boundingBox` van de kaart daarna opnieuw, anders valt een klik buiten de grens (422).
- `waitForURL(/\/speelveld/)` matcht ook `/inloggen?redirect=/speelveld`; gebruik een strengere expressie.
- Echte Overpass deed er 24-37 s over: mock Overpass en Nominatim in e2e (bijv. met `page.route`).
