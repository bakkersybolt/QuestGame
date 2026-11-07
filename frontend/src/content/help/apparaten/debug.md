---
title: Berichten bekijken (Debug)
category: apparaten
keywords: [debug, berichten, mqtt, ruw, afgekeurd, gps, microfoon, werkt niet, controller, fout zoeken]
roles: []
status: published
updated: debug-berichtenlogboek
---

## Wat is het

Op de tab **Debug** van een apparaat zie je elk bericht dat de controller stuurt en elk commando dat de app hem stuurt. Per onderdeel kun je zien wat er heen en weer gaat. Handig als een onderdeel, bijvoorbeeld de GPS of de microfoon, niet doet wat je verwacht.

## Zo doe je het

1. Open een apparaat en kies de tab **Debug**.
2. Kies links een onderdeel, bijvoorbeeld **GPS**. Bovenaan zie je de stand en de volledige melding van het onderdeel, de laatste waarden met hun verloop en de testknop.
3. Onder **Berichten** staat de nieuwste bovenaan. De pijl naar links-onder is een bericht van de controller, de pijl naar rechts-boven een bericht naar de controller.
4. Klik op een bericht om het volledig te zien, met het topic en de grootte.
5. Met **Pauzeren** zet je de lijst stil om rustig te lezen. Met **Kopiëren** of **Downloaden** bewaar je de berichten die je ziet.

## Goed om te weten

- Een **rood** bericht is afgekeurd: het klopt niet met de afspraken tussen controller en app. De reden staat erbij. Zo'n bericht wordt verder niet verwerkt.
- Live-berichten (een paar per seconde) zijn standaard verborgen. Zet **Live-berichten verbergen** uit om ze te zien.
- De app onthoudt de laatste 2000 berichten per apparaat, tot de server opnieuw start.
- Zie ook: [Onderdelen van de controller](onderdelen.md), [Live meekijken en bijwerken](live-en-bijwerken.md)
