---
aangemaakt: 2026-11-14
bron: agent
blokkeert: kan wachten (e2e van sprint 6b; de metingenspecs zijn groen)
gerelateerd:
  - frontend/e2e/player-screens.spec.ts
  - frontend/e2e/onboarding.spec.ts
  - frontend/src/content/help/speler/verbinden.md
---

# Moet scherm #10 weer de kop "Communicator gevonden" krijgen, of passen de e2e-tests zich aan?

## Context

Sinds commit 4b3acac (paneelstijl voor verbinden, controlescherm en kaart, al op `main`) heeft #10 geen kop "Communicator gevonden" meer. Twee e2e-tests wachten daar nog op en falen: `player-screens.spec.ts` ("#10 a wrong code shakes the boxes…") en `onboarding.spec.ts` ("stroom D: code, connect…"). Daardoor draaien in een volledige `npx playwright test` de projecten `flows` en `flows-last` niet. Het hulpartikel `speler/verbinden.md` noemt de kop ook nog. Gevonden in fase 3 van sprint 6b; niet opgelost, want het valt buiten de scope.

## Opties

1. **De e2e-tests en het hulpartikel aanpassen aan de paneelstijl (aanbevolen)**: de stijl is bewust gekozen (schetsen 1b); test op een `data-testid` in plaats van de koptekst.
2. **De kop terugzetten in #10**: dan kloppen tests en hulpartikel weer, maar wijkt het scherm af van de schets.

## Besluit

_Nog open._
