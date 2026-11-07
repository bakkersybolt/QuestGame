---
aangemaakt: 2026-10-26
bron: game-designpartner
blokkeert: kan wachten
gerelateerd:
  - .docs/game-design/brainstorm/opdrachten/besluit.md
  - .docs/game-design/design-docs/quests.md
  - .docs/ontwerp/03-hardware-en-koppeling.md
---

# Welke sensoren krijgt de communicator voor alle opdrachtfamilies?

## Context

Het verhaal is leidend; de elektronica is nog niet vastgelegd. De opdrachtfamilies per wachter vragen deze meetmogelijkheden:

| Meting | Voor | Nu aanwezig? |
| :--- | :--- | :--- |
| Beweging (versnelling) | Rennen, stilstaan, springen, draaien, sluipen, balanceren, stappen tellen | Ja (bewegingssensor) |
| GPS-afstand | Rennen naar een doel, water-afstand | GPS gepland (alleen satellieten, geen posities) |
| Microfoon (geluidsniveau) | Doodstil zijn (ijs) | Nee |
| Lichtsensor | Zonnige plek / schaduwplek (natuur) | Licht/UV gepland voor de buiten-score |
| Temperatuur, vocht | Natuur, regen-bonus (water) | Gepland voor de buiten-score |

Privacy: GPS berekent alleen afstand op de controller; geen posities of route.

## Opties

1. **Alles erin:** alle families volledig meetbaar; meer onderdelen en werk.
2. **Zonder microfoon:** "doodstil zijn" vervalt; ijs heeft dan stilstaan, sluipen en balanceren.
3. **Stapsgewijs:** per wachter de nodige sensor toevoegen wanneer die wachter in het spel komt.

## Besluit

Optie 1 (2026-10-27): alles erin. De testset heeft beweging + kompas, GPS, microfoon, licht/UV en temperatuur/vocht, zodat elke opdrachtfamilie alleen nog software vraagt. GPS blijft privacy-vriendelijk: alleen afstand op de controller. Zie `.docs/hardware/brainstorm/hardware-stack/besluit.md` en `.docs/hardware/design-docs/componenten.md`.

**Notitie 2026-10-27:** de licht/UV-sensor (LTR390) vervalt. De camera meet het licht via zijn automatische belichting; zon/schaduw blijft meetbaar, UV niet meer. Zie `.docs/hardware/brainstorm/behuizing-basis/besluit.md` en `.docs/ontwerp/01-doel.md` (buiten-score, besluit 2026-11-07).
