---
aangemaakt: 2026-10-26
status: besloten
onderwerp: fysiek ontwerp van de communicator
vastgelegd_in: []
---

# Ontwerp van de communicator: besluit

## Vraag
Hoe ziet de communicator (de controller) eruit, hoe draagt de speler hem en hoe bedient hij hem?

## Besluit
De communicator is een **vondst uit Overzij**: een oud, mysterieus apparaat, half techniek en half magie, in de vorm van een **staaf** (zaklamp-achtig).

| Onderdeel | Keuze |
| :--- | :--- |
| Uitstraling | **Expeditiemodel** (schets C): zwart rubber-look, mosgroene ringen en duimknop, stalen kooi om de kop, rubberen stootranden. Gekozen omdat het stevig is en de meeste onderdelen met de **3D-printer** te maken zijn. Schetsen: https://claude.ai/artifact/W28oT63YPRQNW99ERdQ4Ws |
| Vorm en maat | Staaf van ongeveer **20 × 4 cm** |
| Dragen | Aan de broekriem in een **open holster** (kop steekt uit), ook in de hand te gebruiken; **polskoord** onderaan |
| Lantaarnkop | Doorschijnende kop in een kooi van beugels, met een stootrand, die **rondom gloeit in de kleur van de wachter**; voorin een **lens** waar later de camera achter komt |
| Symboolringen | **Vijf ringen** met de symbolen van de wachters op de schacht, die één voor één oplichten als een wachter gewekt is |
| Duimknop | Eén grote knop op de schacht: **rondje starten en stoppen**; later, als de microfoon vrij is, **ingedrukt houden om te praten** |
| Draairing | Onder de kop, met voelbare klikjes: **afstemmen op een wachter**; de kop kleurt mee. In het begin één stand (het maatje), elke gewekte wachter voegt een stand toe |
| Rooster | Net onder de kop, voor **microfoon en speaker** (blijft boven de holster) |
| Onderkant | **USB-C-laadpunt achter een klepje** en een **oog voor het polskoord** |

## Kaders
- **Wel:** magisch en uitnodigend, stevig genoeg voor een kind van 8 buiten.
- **Niet:** een sci-fi-gadget met scherm; geen lang lichtzwaard (slagwapen, breekbaar); geen felle lichtbundel (ogen).
- In de holster zit hij **kop omhoog**, zodat licht- en GPS-sensor vrij zicht hebben en de wachterkleur zichtbaar blijft.

## Uitwerking voor gameplay en verhaal
- Waar de speler de kop op richt, daar "kijkt" de communicator. Dat sluit aan op "kijken naar de andere kant" als de camera vrijkomt.
- Rondjes draaien met de arm voelt als zwaaien met een toverstaf.
- De draairing maakt de beloning voelbaar: elke gewekte wachter is een nieuwe klik-stand en een nieuwe kleur.
- Mogelijk extra (later): de wachter geeft een **draaicombinatie** als geheime code of speurvraag.

- **Let op bij het expeditiemodel:** het lijkt snel op buitensportgerei. De wachtersymbolen, de gloeiende kop en kleine Overzij-details (bijvoorbeeld ingeprinte ornamenten) houden het een vondst uit Overzij.

## Overwogen en afgewezen
- **Schets A, Lantaarn van Overzij** (hout en messing): het meest magisch, maar lastiger te maken.
- **Schets B, Kristalstaf**: koel en volwassen, past vooral bij ijs.
- **Schets D, Zaadstaf** (licht hout, zaadkop): sterke hint naar Elra, maar wordt snel vies en de kop is kwetsbaar.
- **Stoere sci-fi-walkietalkie** met antenne en scherm: botst met de magische natuurwereld van Overzij.
- **Klapmodel** (Star Trek): mooi ritueel, maar een scharnier is kwetsbaar buiten.
- **Echte zaklamp** met lichtbundel: minder magisch, meer stroom.
- **Lichtzwaard**: groot, breekbaar en een slagwapen tussen kinderen.
- **Geen knop**: het rondje start dan pas als de wifi wegvalt.
- **Draairing als functiekiezer**: te veel gadget, te weinig magie.

## Gevolgen voor het ontwerp
- **Knop:** besluit op `.docs/open-vragen/knop-op-controller.md`: optie 1, er komt een knop.
- **Nieuw onderdeel:** een draai-encoder met klikjes (rotary encoder) onder de kop.
- **Led:** een RGB-ledring of -leds in de kop, plus vijf kleine leds of lichtringen voor de symbolen.
- **Ruimte:** batterij, ESP32, GPS, sensoren en later speaker, microfoon en camera moeten in een koker van ongeveer 4 cm doorsnede passen.
- De lichtsensor en GPS-antenne moeten bij de kop zitten, boven de holster.

## Input voor Claude Code
- Duimknop: kort drukken = rondje starten of stoppen; ingedrukt houden = praten (pas na het vrijspelen van de microfoon).
- Draairing: de firmware kent per speler de vrijgespeelde wachters en laat alleen die standen toe; de kop toont de kleur van de gekozen wachter.
- Symboolringen tonen welke wachters gewekt zijn.

## Open vragen
- Kleuren van wind en water (al open bij de elementen).
- Welke delen 3D-geprint worden en welk materiaal (bijv. PETG of TPU voor de stootranden).
- Hoe de speler de lantaarnkop in het verhaal "ontdekt" (pakketje, vondst op het erf).
