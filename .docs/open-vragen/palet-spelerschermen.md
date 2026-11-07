---
aangemaakt: 2026-11-07
bron: agent
blokkeert: kan wachten
gerelateerd:
  - .docs/ontwerp/07-navigatie-en-uitstraling.md
  - .docs/game-design/design-docs/GQ-stijlgids.md
  - .docs/sprints/sprint-5-onboarding/mockups/
  - frontend/src/assets/brand/tokens.css
---

# Welk palet krijgen de spelerschermen: "Runen van Overzij" of "nacht-rood-goud"?

## Context

De mockups van sprint 5 (#10, #2, #11 in `.docs/sprints/sprint-5-onboarding/mockups/`) gebruiken de stijl "Runen van
Overzij" uit de GQ-stijlgids: bruin-goud, perkament en runen. De notitie bovenaan
`07-navigatie-en-uitstraling.md` (2026-10-28) zegt dat die stijl het oude palet "nacht-rood-goud" vervangt en dat
Claude Code de tokens daarop aanpast. Dat is nooit gebeurd: `tokens.css` en `design-rules.md` beschrijven nog
"nacht-rood-goud" (nachtpaars-blauw, vuurrood, goud). Track C (sprint 5) heeft de spelerschermen gebouwd met de
huidige tokens, dus de schermen lijken qua vorm op de mockups maar niet qua kleur.

In de integratie van sprint 5 zijn er twee elementtokens bij gekomen (`--element-water` diepblauw,
`--element-wind` lavendel), passend bij het huidige palet en bij de wachterkleuren in de backend.

Tijdelijk gekozen: de huidige tokens ("nacht-rood-goud"), zie `frontend/src/assets/brand/tokens.css`.

## Opties

1. **Hele app naar "Runen van Overzij" (aanbevolen)**: één stijl, zoals het besluit van 2026-10-28 zegt; de tokens
   en `design-rules.md` veranderen met de skill `design-system`, en elk scherm wordt opnieuw nagekeken in beide
   thema's. Kost een aparte ronde (± een plak), het best vóór sprint 8 (#3, #4).
2. **Alleen de spelerschermen in "Runen van Overzij"**: een tweede set tokens voor `meta.layout === 'player'`
   (alleen donker); beheer blijft "nacht-rood-goud". Dicht bij de mockups, maar twee paletten om bij te houden.
3. **"nacht-rood-goud" houden**: de notitie in `07-navigatie-en-uitstraling.md` en de stijlgids aanpassen; de mockups
   gelden alleen voor indeling, niet voor kleur. Geen werk, maar de mockups en de stijlgids lopen uiteen met de app.

## Besluit

_Nog open._
