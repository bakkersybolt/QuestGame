---
aangemaakt: 2026-10-24
bron: gebruiker
prioriteit: laag
bestanden:
  - .claude/skills/sprint-plan/SKILL.md
---

# E2E met Playwright vastleggen in de skill sprint-plan

## Wat

Neem in de skill `sprint-plan` op dat elke integratiefase een Playwright-scenario schrijft of bijwerkt
(`npm run test:e2e`, backend 8210 met `EXTERNAL_FIXTURES_DIR`, Vite 5310), met de tips hieronder.

## Waarom

De opzet en het scenario voor stroom A staan er sinds sprint 2 (`frontend/e2e/play-area.spec.ts`). Alleen de
werkafspraak in de skill ontbreekt (de tips hieronder zitten al in de helpers van
`frontend/e2e/support/map.ts`, zoals `drawPolygon`, `dragMarker` en `waitForMapToSettle`); een skill wijzigen vraagt akkoord van de gebruiker.

## Tips voor een scenario op de kaart (sprint 2, fase 3)

- **Na een adres:** wacht tot de basismarker stilstaat (drie gelijke metingen, elke 500 ms) in plaats van een vaste
  pauze. Tekenen tijdens de `flyTo` mist.
- **Veelhoek met Geoman:** klik `.leaflet-pm-icon-polygon`, klik de hoeken met `page.mouse.click` en sluit met de
  actie "Bewaar" (`.leaflet-pm-action.action-finish`). Het eerste hoekpunt kan onder die knop liggen.
- **Lijn:** klik op het laatste punt nog een keer om hem af te maken. Verschuiven: `.leaflet-pm-icon-drag`.
- **Meet de kaart opnieuw** na elke wijziging erboven (een melding die verdwijnt verschuift hem).
- **Marker slepen naar de rand:** Leaflet schuift de kaart mee (`autoPan`). Vergelijk de positie met de
  basismarker, niet met het scherm.
- **Dialoog:** wacht tot een dialoog dicht is voordat je op de kaart sleept; de overlay vangt de muis.
- `toHaveURL(/\/speelveld/)` matcht ook `/inloggen?redirect=/speelveld`; gebruik een strengere expressie.
