---
aangemaakt: 2026-10-25
status: besloten
onderwerp: elementen, jaargetijden en de kringloop
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/elementen.md
  - .docs/game-design/design-docs/verhaal.md
---

# Elementen: besluit

> **Herzien (2026-10-25)** door [`../grote-verhaal/besluit.md`](../grote-verhaal/besluit.md): water wordt het lente-element (rustig wandelen) en natuur wordt de vijfde, vergeten wachter (lang buiten zijn). De rest van dit besluit (kringloop volgens het jaar, woordkeus, jaargetijde) blijft staan.

## Vraag
Welke namen krijgen de energiesoorten, en wat betekenen de elementen in het verhaal? (Voorlopig besluit: "voor nu akkoord".)

## Besluit
De energiesoorten zijn de **elementen**: **vuur, ijs en natuur blijven**, en **wind** komt erbij als vierde. Elk element hoort bij een **jaargetijde**:

| Jaargetijde | Element | Quest-type | Status |
| :--- | :--- | :--- | :--- |
| Zomer | Vuur | `run_intervals` (rennen) | In de PoC |
| Herfst | Wind | springen (nieuw quest-type) | Na de PoC; in seizoen 1 alleen in het verhaal |
| Winter | IJs | `stand_still` (stilstaan) | In de PoC |
| Lente | Natuur | `be_outside` (lang buiten zijn) | In de PoC |

**Het verhaal:** de parallelle wereld wordt bedreigd door een **kwade energie** (de "kracht" uit het eerdere besluit). De elementen zijn uit balans geraakt. Elk element kan een ander temmen, in een **kringloop die het jaar volgt: elk jaargetijde verdrijft het vorige**:

- wind temt vuur (herfst na zomer)
- ijs temt wind (winter na herfst)
- natuur temt ijs (lente na winter)
- vuur temt natuur (zomer na lente)

Alleen **samen** kunnen de elementen de kwade energie verdrijven. De speler helpt de elementen weer in balans te brengen en zo de wereld te redden.

**Jaargetijden en het verhaal:** in de parallelle wereld is het **hetzelfde jaargetijde als buiten**, en het element van dat jaargetijde is daar op dat moment het sterkst. Een verhaalseizoen (± 1 maand) staat los van de kalender.

**Goud** blijft het licht dat oplicht als een bericht echt aankomt: het teken van een gehaalde quest.

## Kaders
- **Wel:** "in balans brengen", "temmen", "verdrijven".
- **Niet:** "aanvallen", "verslaan" of vechten; de elementen zijn niet echt goed of slecht, alleen uit balans.

## Uitwerking voor gameplay en verhaal
- Een bericht kan om een mix van elementen vragen; het element van het huidige jaargetijde kan extra waard zijn of vaker voorkomen.
- Een opdracht kan uitleggen waarom juist dit element nodig is ("de ijsstorm is te sterk, alleen natuur kan hem temmen").
- Nu (eind oktober) is het herfst: wind is het sterkst in de parallelle wereld, terwijl de speler wind nog niet kan opwekken. Dat kan een mooi mysterie zijn voor seizoen 1.

## Overwogen en afgewezen
- **Nieuwe namen (Vonk, Kristal, Wortel of Bliksem, Stilte, Wind):** vuur, ijs en natuur bestaan al in de vormgeving en passen bij de jaargetijden.
- **De oorspronkelijke kringloop (wind > vuur > ijs > natuur > wind):** liep niet gelijk met de jaargetijden; gekozen is de volgorde van het jaar.

## Gevolgen voor het ontwerp
- **Vraagt nieuw quest-type:** springen voor wind (waarschijnlijk met de bestaande bewegingssensor; na de PoC).
- Een **vierde elementkleur** voor wind in `ontwerp/07-navigatie-en-uitstraling.md`.
- De app moet het huidige jaargetijde kennen (uit de datum; noordelijk halfrond).

## Input voor Claude Code
- Claude krijgt het huidige jaargetijde en de ontdekte elementen mee bij het schrijven van een hoofdstuk.
- Elk quest-type heeft een element; wind wordt actief zodra springen een quest-type is.
- De kringloop en de woordkeus (temmen, in balans brengen) staan in de regels voor het verhaal.

## Open vragen
- Welke kleur krijgt wind?
- Hoe zwaar telt het element van het jaargetijde mee?
- Namen van de wachter, de wereld en de kwade energie.
