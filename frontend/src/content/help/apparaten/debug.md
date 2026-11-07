---
title: Berichten bekijken (Debug)
category: apparaten
keywords: [debug, berichten, mqtt, afgekeurd, gps, microfoon, diagnose, satellieten, werkt niet]
roles: []
status: published
updated: debug-berichtenlogboek
---

## Wat is het

Op de tab **Debug** van een apparaat zie je per onderdeel elk bericht van en naar de controller. Handig als een onderdeel, zoals de GPS of de microfoon, niet doet wat je verwacht.

## Zo doe je het

1. Open een apparaat en kies de tab **Debug**.
2. Kies links een onderdeel. Bovenaan staan de stand, de volledige melding, de laatste waarden met hun verloop en de testknop.
3. Onder **Berichten** staat de nieuwste bovenaan. Pijl naar links-onder: van de controller. Pijl naar rechts-boven: naar de controller.
4. Klik op een bericht om het volledig te zien, met het topic en de grootte.
5. Bij de **GPS** en de **Microfoon** stuurt **Diagnose aan** twee minuten lang elke seconde wat het onderdeel ziet. Bij de GPS zie je ook welke satellieten hij ontvangt en hoe sterk. Een positie verstuurt de controller nooit.
6. Met **Pauzeren** zet je de lijst stil om rustig te lezen. Met **Kopiëren** of **Downloaden** bewaar je de berichten die je ziet.

## Goed om te weten

- Een **rood** bericht is afgekeurd: het klopt niet met de afspraken tussen controller en app. De reden staat erbij. Zo'n bericht wordt verder niet verwerkt.
- Live-berichten (een paar per seconde) zijn standaard verborgen. Zet **Live-berichten verbergen** uit om ze te zien.
- De app onthoudt de laatste 2000 berichten per apparaat, tot de server opnieuw start.
- Zie ook: [Onderdelen van de controller](onderdelen.md), [Live meekijken en bijwerken](live-en-bijwerken.md)
