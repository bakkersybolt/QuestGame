---
aangemaakt: 2026-10-25
status: besloten
onderwerp: het grote verhaal (wachters, Grauwte, natuurwachter)
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/verhaal.md
  - .docs/game-design/design-docs/elementen.md
---

# Het grote verhaal: besluit

## Vraag
Wat is het overkoepelende verhaal: wie zijn de wachters, wat is de Grauwte, waar komt die vandaan en hoe eindigt het? Dit besluit **herziet** de koppeling van elementen en jaargetijden uit `brainstorm/elementen/besluit.md`.

## Besluit
De parallelle wereld heet **Overzij** en ligt op het erf. Overzij heeft **vier wachters**, elk met een element en een jaargetijde: **wind** (herfst), **ijs** (winter), **water** (lente) en **vuur** (zomer). Er is ook een **vijfde wachter: natuur**, de sterkste van allemaal.

De vier wachters zijn de natuurwachter **vergeten en buitengesloten**. Daardoor heeft de natuurwachter Overzij in de **Grauwte** gehuld: de wereld is grijs, de elementen zijn uit balans en de vier wachters slapen.

De speler maakt de wachters **een voor een wakker** en brengt hun energie **in balans**. Elke wachter die wakker wordt, brengt de **kleur** van zijn element terug. Als alle vier in balans zijn, gaan ze samen de natuurwachter **zoeken en helpen**: ze geven hem zijn plek terug. Pas dan verdwijnt de Grauwte en komt alle kleur terug.

**De onthulling:** lang buiten zijn voedt al die tijd de natuurwachter. Dat ontdekt de speler pas laat in het verhaal.

Zo zit er een link met het klimaat in (de natuur vergeten en haar haar plek teruggeven), zonder dat het belerend wordt.

## Kaders
- **Wel:** helpen, zoeken, vinden, een plek teruggeven, verzoening.
- **Niet:** bevechten, aanvallen, verslaan. De natuurwachter is niet slecht, maar vergeten en eenzaam.
- **Niet belerend:** het verhaal vertelt geen klimaatles; de speler ontdekt het zelf.

## Uitwerking voor gameplay en verhaal

| Wachter | Jaargetijde | Hoe je energie opwekt | Temt | Status |
| :--- | :--- | :--- | :--- | :--- |
| Vuur | Zomer | Rennen (`run_intervals`) | Water (verdampen) | PoC |
| Wind | Herfst | Springen (nieuw quest-type) | Vuur | Na de PoC |
| IJs | Winter | Stilstaan (`stand_still`) | Wind | PoC |
| Water | Lente | Rustig wandelen, "stromen" (nieuw quest-type) | IJs (de dooi) | Na de PoC |
| Natuur (vijfde) | — | Lang buiten zijn (`be_outside`) | — | PoC |

- **Kringloop:** elk jaargetijde verdrijft het vorige: wind temt vuur, ijs temt wind, water temt ijs, vuur temt water.
- **Kleur terug:** de game-map begint grijs en krijgt kleur naarmate de speler wachters wekt en plekken bevrijdt. Dit kan al met de bestaande game-map.
- **Na de PoC:** foto's van Overzij die eerst grijs zijn en steeds meer kleur krijgen (zie `.docs/open-vragen/foto-van-de-andere-kant.md`).
- **Timing:** wanneer welke wachter wakker wordt, bepalen we later.

## Overwogen en afgewezen
- **Natuur als lente-element (eerste elementenbesluit):** natuur wordt de vijfde, vergeten wachter; water neemt de lente over.
- **De Grauwte zonder oorzaak:** mist een geheim om te ontrafelen.
- **Een kwade tegenstander die verslagen moet worden:** te gewelddadig en past niet bij de boodschap.

## Gevolgen voor het ontwerp
- **Vraagt nieuw quest-type:** springen (wind) en rustig wandelen (water). De controller onderscheidt lopen al van rennen.
- Elementkleuren: er komen kleuren bij voor wind en water, en ijs en water moeten goed te onderscheiden zijn (`ontwerp/07-navigatie-en-uitstraling.md`).
- De game-map krijgt een grijze toestand die per plek of gebied kleur krijgt.

## Input voor Claude Code
- De game-map toont Overzij grijs en kleurt in naarmate de speler voortgang maakt.
- Per speler: welke wachters wakker zijn en het energieniveau per element (de balans).
- Claude krijgt mee welke wachters wakker zijn en hoe de balans staat, en schrijft volgens de regels: nooit bevechten, de natuurwachter blijft tot de onthulling een mysterie.

## Open vragen
- Namen van de wachters.
- Wanneer welke wachter wakker wordt (timing over de seizoenen).
- Kleuren voor wind en water.
- Wie van de wachters is het maatje dat als eerste contact maakt?
