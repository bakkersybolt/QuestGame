---
bijgewerkt: 2026-10-26
besluiten:
  - .docs/game-design/brainstorm/communicator/besluit.md
---

# De communicator

## Samenvatting
De communicator is een **vondst uit Overzij** in de vorm van een stevige staaf van ongeveer **20 × 4 cm**, in de stijl van het **expeditiemodel**: zwart rubber-look, mosgroene accenten en een gloeiende **lantaarnkop** in een kooi van beugels. De speler draagt hem in een **holster aan de riem** en gebruikt hem ook in de hand. De meeste onderdelen worden **3D-geprint**.

## Uitwerking

| Onderdeel | Wat | Rol in het spel |
| :--- | :--- | :--- |
| Lantaarnkop | Doorschijnende kop met kooi en stootrand; gloeit rondom in de wachterkleur; lens voorin | Toont met welke wachter de speler verbonden is; later de camera ("kijken naar de andere kant") |
| Draairing | Onder de kop, met voelbare klikjes | Afstemmen op een wachter; één stand per gewekte wachter |
| Rooster | Net onder de kop | Microfoon en speaker, zodra die vrijgespeeld zijn |
| Duimknop | Grote mosgroene knop op de schacht | Rondje starten en stoppen; later ingedrukt houden om te praten |
| Symboolstrook | Vijf lampjes met de symbolen van de wachters | Licht op per gewekte wachter; de vijfde blijft leeg tot de onthulling van Elra |
| Onderkant | USB-C achter een klepje, oog voor het polskoord | Opladen ("de communicator moet rusten") |
| Holster | Open koker aan de riem, kop omhoog | Licht- en GPS-sensor houden vrij zicht |

Schetsen van de vier overwogen richtingen: https://claude.ai/artifact/W28oT63YPRQNW99ERdQ4Ws (gekozen: C, Expeditiemodel).

## Regels voor het verhaal en de AI
- De communicator is een vondst uit Overzij, geen gadget: beschrijf hem nooit met technische woorden als "sensor" of "GPS".
- Richten met de kop is "kijken"; draaien aan de ring is "afstemmen" op een wachter.
- Gebruik alleen knoppen en functies die al vrijgespeeld zijn.

## Voor de implementatie
- Draai-encoder met klikjes; de firmware laat alleen standen van gewekte wachters toe.
- RGB-led(s) in de kop en vijf leds in de symboolstrook.
- Duimknop: kort drukken = rondje starten of stoppen; lang drukken = praten (na vrijspelen).
- Alles moet passen in een koker van ongeveer 4 cm doorsnede; licht- en GPS-sensor bij de kop.

## Nog open
- Welke delen 3D-geprint worden en met welk materiaal (bijv. PETG, TPU voor stootranden).
- De kleuren van wind en water.
- Hoe de speler de communicator in het verhaal krijgt (pakketje of vondst op het erf).
