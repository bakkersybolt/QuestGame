---
aangemaakt: 2026-10-27
bron: hardware-assistent
blokkeert: kan wachten
gerelateerd:
  - .docs/hardware/brainstorm/hardware-stack/besluit.md
  - .docs/game-design/design-docs/communicator.md
  - .docs/ontwerp/03-hardware-en-koppeling.md
---

# Hoe past de aan/uit-schakelaar van de communicator in het verhaal?

## Context

De communicator krijgt een fysieke aan/uit-schakelaar (verzonken schuifje bij het USB-C-klepje). Zonder schakelaar loopt de batterij in de kast leeg, omdat het apparaat continu meet. Sybolt gaf aan dat het verhaal hiervoor iets mag veranderen.

Gevolgen:
- In `communicator.md` staat nu geen schakelaar; de onderkant krijgt er een bij.
- Als de communicator uit staat, logt hij niets. Vergeet de speler hem aan te zetten, dan telt het rondje niet. De duimknop start het rondje; de schakelaar zet alleen het apparaat aan.
- Laden werkt alleen als de schakelaar aan staat (in de testopstelling; bij het eigen bord kan dat anders).

## Opties

1. **"Wekken en laten rusten":** aanzetten = de communicator wekken (de kop gloeit op), uitzetten = laten rusten. Sluit aan bij "de communicator moet rusten" bij het laden.
2. **Schakelaar onzichtbaar in het verhaal:** het is gewoon het apparaat aanzetten, zoals een zaklamp; het verhaal noemt het niet.
3. **Automatisch aan bij oppakken:** de schakelaar blijft voor ouders (opbergen, vakantie), en de communicator wordt in diepe slaap gewekt door beweging. Vraagt meer van de firmware.

## Besluit

_Nog open (game-designer)._
