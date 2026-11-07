---
aangemaakt: 2026-11-07
bron: sprint-5 (verbetervoorstel 5)
prioriteit: middel
bestanden:
  - frontend/playwright.config.ts
  - frontend/e2e/onboarding.spec.ts
  - frontend/e2e/play-area.spec.ts
---

# E2E-specs onafhankelijk van elkaar maken

## Wat

De speelveld-specs gaan uit van een leeg speelveld; `onboarding.spec.ts` tekent er een. Daarom draait die spec in een
tweede Playwright-project `flows` na de andere, en wordt hij overgeslagen als een andere spec faalt. Geef elke spec
een eigen begintoestand, bijvoorbeeld met een reset-endpoint dat alleen bij `DEBUG` bestaat, of per spec een eigen
speelveld. Noem daarna in het bouwplan van een e2e-fase welke gedeelde staat de specs aannemen.

## Waarom

Uit het sprintverslag van sprint 5: het project `flows` was een omweg en maakt de volgorde van specs belangrijk.
