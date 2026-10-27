---
bijgewerkt: 2026-10-25
besluiten:
  - .docs/game-design/brainstorm/elementen/besluit.md
  - .docs/game-design/brainstorm/grote-verhaal/besluit.md
  - .docs/game-design/brainstorm/namen/besluit.md
  - .docs/game-design/brainstorm/opdrachten/besluit.md
---

# Elementen

## Samenvatting
De speler verzamelt energie in vier **elementen**, elk met een wachter en een jaargetijde: vuur, wind, ijs en water. Daarnaast is er een vijfde: **natuur**, de vergeten wachter. In Overzij zijn de elementen uit balans door de **Grauwte**. Elk element kan een ander temmen; als alle vier in balans zijn, kunnen ze samen de natuurwachter vinden en helpen. Zie voor het verhaal [`verhaal.md`](verhaal.md).

## Uitwerking

| Element | Jaargetijde | Hoe je het opwekt | Temt | Kleur | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Vuur | Zomer | Rennen (`run_intervals`) | Water (verdampen) | Vuurrood | PoC |
| Wind | Herfst | Springen (nieuw quest-type) | Vuur | Nog te kiezen | Na de PoC |
| IJs | Winter | Stilstaan (`stand_still`) | Wind | IJsblauw | PoC |
| Water | Lente | Afstand: stappen en GPS-afstand (nieuw quest-type) | IJs (de dooi) | Nog te kiezen | Na de PoC |
| Natuur (vijfde) | — | Lang buiten zijn (`be_outside`) | — | Jadegroen | PoC |

- **Kringloop:** elk jaargetijde verdrijft het vorige. Wind temt vuur, ijs temt wind, water temt ijs, vuur temt water. Natuur staat buiten de kringloop.
- **Wachters:** Firo (vuur), Wian (wind), Ysa (ijs), Nera (water) en Elra (natuur, vergeten).
- **Balans:** de speler moet de vier elementen op hetzelfde niveau brengen.
- **Jaargetijde:** in de parallelle wereld is het hetzelfde jaargetijde als buiten; dat element is daar het sterkst.
- **Goud:** licht op als een bericht aankomt, het teken van een gehaalde quest.
- De speler **ontdekt** de elementen een voor een. In de PoC kunnen vuur, ijs en natuur worden opgewekt; wind en water bestaan dan alleen in het verhaal.

## Regels voor het verhaal en de AI
- Gebruik "in balans brengen", "temmen" en "verdrijven", nooit "aanvallen" of "verslaan".
- Elementen zijn niet goed of slecht, alleen uit balans. De natuurwachter is vergeten, niet slecht; noem natuur-energie pas laat als zijn voeding.
- Gebruik alleen elementen die de speler al ontdekt heeft als opdracht; andere mogen in het verhaal voorkomen.
- Noem het huidige jaargetijde en het sterkste element waar het past.

## Voor de implementatie
- Het huidige jaargetijde uit de datum (noordelijk halfrond) gaat mee naar Claude.
- Per speler: energie per element en welke elementen ontdekt zijn.
- Na de PoC: quest-types springen (wind) en afstand (water); zie [`quests.md`](quests.md), en kleuren voor wind en water.

## Nog open
- De kleuren van wind en water (water moet goed te onderscheiden zijn van ijs).
- Hoe zwaar het element van het jaargetijde meetelt.
