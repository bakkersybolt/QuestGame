---
title: Live meekijken en bijwerken
category: apparaten
keywords: [live, grafiek, ping, vertraging, traag, rollback, update, bijwerken, opstartreden, controller]
roles: []
status: published
updated: sprint-4
---

## Wat is het

Op de tab **Live** van een apparaat zie je een paar keer per seconde wat de controller meet: vrij geheugen, vrij PSRAM, wifi-signaal en chiptemperatuur. Met **Ping** meet je hoe snel de controller reageert.

## Zo doe je het

1. Open een apparaat en kies de tab **Live**.
2. Kies een duur (30 tot 300 s) en een frequentie (1 tot 10 Hz).
3. Klik op **Start**. De grafieken tonen de laatste 60 seconden. Na de gekozen duur stopt het vanzelf; eerder stoppen kan met **Stop**.
4. Klik op **Ping**. Je ziet de vertraging in ms; de laatste vijf blijven staan.

## Goed om te weten

- Live metingen worden niet bewaard. De gewone meting elke 10 seconden wel.
- Naast de knoppen staat hoeveel berichten per seconde er echt binnenkomen. Is dat minder dan je koos, dan is de wifi zwak of druk.
- In het thuisnetwerk is een ping meestal onder de 200 ms.
- Staat er **De controller is niet verbonden**, dan zijn de knoppen uit tot de controller weer online is.
- **De controller is bezig met bijwerken**: er komt net een nieuwe versie op. Probeer het daarna opnieuw.
- Een nieuwe versie van de controller zet de beheerder erop met PlatformIO, zonder kabel. Dat kan niet vanuit de app.
- Op de tab **Overzicht** staat bij **Opstartreden** waarom de controller voor het laatst opstartte. **Teruggezet na mislukte update** betekent dat de nieuwe versie niet goed opstartte: de controller draait weer de vorige versie. Vraag de beheerder het opnieuw te proberen.
