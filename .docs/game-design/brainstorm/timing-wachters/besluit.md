---
aangemaakt: 2026-10-26
status: besloten
onderwerp: wanneer welke wachter wakker wordt
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/verhaal.md
---

# Timing van de wachters: besluit

## Vraag
In welke volgorde worden de wachters wakker, en wie is het maatje?

## Besluit
De wachters **volgen de echte jaargetijden**. De eerste die wakker wordt, is de wachter van het jaargetijde waarin de speler begint: alleen het element dat in Overzij op dat moment het sterkst is, kan het signaal naar onze wereld sturen. **Die eerste wachter is het maatje.** Daarna volgen de andere in de volgorde van het jaar.

- Voor het neefje (start in de herfst van 2026) is het maatje **Wian**, niet Firo.
- Elke speler krijgt zo een eigen begin, afhankelijk van wanneer hij start.
- Het **tempo** (hoe lang het duurt voordat de volgende wachter wakker wordt) blijft open. Dat hangt af van hoe goed het verhaal te vertellen is en hoe uitdagend de opdrachten blijven.

## Kaders
- **Wel:** de link tussen het weer buiten en de wachter die op dat moment sterk is.
- **Niet:** een vast maatje voor iedereen.

## Uitwerking voor gameplay en verhaal
- Start in de herfst: Wian, dan Ysa (winter), Nera (lente), Firo (zomer). Daarna Elra.
- Het verhaal moet voor elk start-jaargetijde werken: het eerste hoofdstuk wordt geschreven vanuit de wachter van dat moment.

## Overwogen en afgewezen
- **Vaste volgorde met Firo als maatje, één per maand:** overzichtelijk, maar los van de echte wereld.
- **Een vast maatje met de rest in de volgorde van het jaar:** minder logisch in het verhaal.

## Gevolgen voor het ontwerp
- De app moet het jaargetijde bij de start van de speler kennen en per speler het maatje vastleggen.

## Input voor Claude Code
- Per speler: startdatum, maatje (de wachter van het start-jaargetijde) en welke wachters wakker zijn.
- Claude schrijft het begin vanuit het maatje.

## Open vragen
- Het tempo: hoeveel opdrachten of weken per wachter.
- Wat gebeurt er als het jaargetijde van de volgende wachter al voorbij is voordat hij wakker wordt?
