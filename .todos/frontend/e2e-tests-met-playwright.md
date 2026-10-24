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
