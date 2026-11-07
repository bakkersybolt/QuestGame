---
aangemaakt: 2026-10-27
bron: hardware-assistent
blokkeert: kan wachten
gerelateerd:
  - .docs/game-design/design-docs/communicator.md
  - .docs/hardware/design-docs/behuizing.md
  - .docs/hardware/design-docs/componenten.md
---

# Draairing of 1x4-keypad om af te stemmen op een wachter?

## Context

In `.docs/game-design/design-docs/communicator.md` staat een draairing onder de kop, met voelbare klikjes. De speler draait eraan om "af te stemmen" op een wachter, met één stand per gewekte wachter. De hardware hiervoor was de Modulino Knob (draai-encoder).

Bij het passen van de onderdelen in Fusion (koker Ø40 buiten, **Ø34 binnen**) blijkt dat de Modulino Knob niet past:
- Ligt de lange kant langs de staaf, dan is hij **41 mm** lang in een ringzone van **30 mm** (11 mm te lang). De hoeken van de doorsnede van 26 × 26 steken bovendien **1,4 mm** buiten Ø34 uit.
- Staat de knopas langs de staaf (nodig voor een ring die om de staaf draait), dan ligt het bordje van 41 × 26 plat. Dat is ongeveer **7 mm** te breed voor Ø34.
- Naast de Modulino is in de ringzone geen plek meer voor de microfoon en de versterker.

Sybolt kiest daarom voorlopig een **1x4-membraankeypad** (Tinytronics SKU 001341, ca. €1,50) als selectieknoppen in plaats van de draairing. De draairing blijft geparkeerd.

Maten van het keypad: Tinytronics noemt 77 × 70 mm. Dat is vermoedelijk de folie met de lintkabel. Gangbaar is ~69 × 20 × 0,8 mm met een lint van ~10 mm breed. Na levering nameten.

## Gevolgen

- **Game-design:** het verhaal en de bediening van het afstemmen moeten worden aangepast. Je drukt dan op 4 knoppen in plaats van draaien en drukken. Bijvoorbeeld één knop per wachter (maximaal 4), of twee knoppen voor vorige/volgende plus een knop om te bevestigen. Dat besluit ligt bij de game-designer.
- **Pinnen:** een 1x4-keypad heeft 5 draden (gemeenschappelijk + 4). Mijn voorstel is een **weerstandsladder op 1 ADC-pin**: elke knop geeft een eigen spanning, en de firmware herkent welke knop is ingedrukt. Je herkent dan één knop tegelijk, en dat is genoeg voor kiezen. Het alternatief is 4 GPIO's met interne pull-ups en de gemeenschappelijke draad aan GND.
- **Behuizing:** een plat membraan past niet op een ronde koker. In Fusion staat nu een vlak, verhoogd plateau van 22 mm breed (minimaal 2 mm wand eronder) met een sleuf van 12 × 2 mm voor de lintkabel. Het plateau steekt maximaal ~2 mm buiten Ø40 uit en het keypad ~2,4 mm. De randen moeten nog afgerond worden.
- **Ringzone komt vrij:** daar passen nu de microfoon, de versterker en het kompas. Het kompas zit dan ook verder van de accu en de batterijmeter, en dat is beter voor de meting.

## Opties

1. **1x4-membraankeypad (gekozen door Sybolt, voorlopig):** goedkoop, plat, al besteld. Wel een plateau op de koker, en het gevoel van draaien en afstemmen verdwijnt.
2. **Platte encoder die de geprinte ring aandrijft:** een losse, kleine draai-encoder (~12 mm) met een tandwieltje of wrijvingswiel tegen de binnenkant van een 3D-geprinte ring. Dit houdt het draaien met klikjes uit het game-design, maar is lastiger te bouwen en af te dichten.
3. **Ring-encoder (holle as):** een encoder met een gat in het midden, waar kabels doorheen kunnen. De ring zit direct op de as. Dit komt het dichtst bij het game-design, maar ik moet nog uitzoeken of er een past binnen Ø34 en wat hij kost.

## Aanvulling 2026-10-27

Sybolt heeft twee extra besluiten genomen (zie `.docs/hardware/brainstorm/behuizing-basis/besluit.md`):

- **Symboollampjes vervallen.** De vijf lampjes op de schacht (symboolstrook, HW-09) gaan eruit; het keypad komt op die plek. Daarmee is ook de vraag voor de game-designer: **hoe ziet de speler welke wachters gewekt zijn?** Bijvoorbeeld:
  - de kop toont de kleuren van de gewekte wachters één voor één als je de duimknop indrukt;
  - het is alleen te zien in de app;
  - de vier keypad-knoppen krijgen elk een wachtersymbool (bedrukt of als sticker).
- **LTR390 vervalt.** De camera meet het licht. Dat raakt de bediening niet, maar staat in `.docs/ontwerp/01-doel.md` (besluit 2026-11-07).
- De ringzone is nu een vaste band met het rooster (mic, kompas, speaker). De Modulino Knob is voor de testset vervallen.

## Besluit

_Nog open. Voorlopig optie 1 voor de testset. De game-designer beslist hoe afstemmen met knoppen werkt, of dat de draairing terugkomt via optie 2 of 3, en hoe de speler de gewekte wachters ziet zonder symboolstrook._
