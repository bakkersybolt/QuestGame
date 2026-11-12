---
aangemaakt: 2026-10-29
bron: gebruiker
prioriteit: laag
bestanden:
  - frontend/src/test/fixtures/device.ts
  - frontend/src/assets/brand/tokens.css
---

# Gedeelde grafiek-testhulpen en chart-tokens (fundament van sprint 7)

## Wat

De gedeelde unovis-mock `frontend/src/test/unovisStub.ts` is er sinds het fundament van sprint 6 (`LivePanel.spec.ts`
en `DeviceDetailView.spec.ts` gebruiken hem). Nog open, in het fundament van sprint 7 (kalibratie):

- `makeAckEvent` in `frontend/src/test/fixtures/device.ts`;
- gevalideerde chart-tokens (`--chart-1…`) in de design tokens, licht en donker (skill `design-system`).

## Waarom

De unovis-mock staat nu in twee specs en acks worden lokaal gebouwd. Bij de kalibratie komen er meer grafieken met
meerdere reeksen (verbetervoorstel 10 in het sprintverslag van sprint 4).
