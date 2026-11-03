# Schermen

Elk scherm heeft een nummer (#1, #2, ...), zodat het bouwplan en de sprintverslagen ernaar kunnen verwijzen.

Er zijn twee soorten schermen: die voor de **speler** (groot, verhalend en kindvriendelijk) en die voor **beheer** (praktisch). Alle schermen behalve #1 vragen het wachtwoord (zie `05-api-en-toegang.md`).

Toestanden overal, tenzij hieronder anders staat: een skelet tijdens het laden, een foutmelding met de knop "Opnieuw" bij een fout, en een korte melding (toast) bij een geslaagde actie.

## Voor de speler

### #1 Inloggen

- **Route:** `/inloggen`
- **Doel:** het wachtwoord invullen.
- **Inhoud:** één wachtwoordveld.
- **Acties:** "Inloggen" (`POST /auth/login`), daarna naar #2, of naar de pagina die werd opgevraagd.
- **Toestanden:** bij een fout wachtwoord de melding "Wachtwoord onjuist"; na 10 foute pogingen binnen een minuut "Te veel pogingen, wacht een minuut". Dit scherm heeft geen navigatie.
- **Toegang:** iedereen. Staat de beveiliging lokaal uit, dan wordt dit scherm overgeslagen.

### #2 Avontuur (startscherm)

- **Route:** `/`
- **Doel:** het huidige hoofdstuk en de quest volgen, van begin tot resultaat.
- **Stand na sprint 1:** tijdelijk een startscherm in de nieuwe stijl ("Je avontuur begint binnenkort") met de link "Speelveld instellen" naar #5. Het echte scherm komt in sprint 5 (verhaal).
- **Inhoud:** het nieuwste hoofdstuk (`GET /chapters`) met de quest, de status van de controller (`GET /devices`) en het laatste rondje bij de quest. Live bijgewerkt via de WebSocket `/devices/stream` (berichten `quest`, `outing` en de apparaatstatus).
- **Acties en toestanden**, afhankelijk van de stand:

| Stand | Wat de speler ziet | Actie |
| :--- | :--- | :--- |
| Nog geen hoofdstuk, of de laatste quest gehaald | Uitnodiging voor een nieuw hoofdstuk | "Nieuw hoofdstuk" (`POST /chapters`); laadanimatie terwijl Claude schrijft (± 10 s) |
| Quest `open` | Het hoofdstuk en de quest als grote kaart | "Stuur naar controller" (`POST /quests/{id}/send`) |
| Quest `sent`, geen rondje bezig | "Ga naar buiten!" | |
| Rondje bezig (controller offline of stukken komen binnen) | "Wachten op controller…" met het tijdstip van het laatste contact | |
| Rondje berekend, quest gehaald | Het resultaat, bijv. "22 min buiten, 3× gerend ✅" | "Volgend hoofdstuk" |
| Rondje berekend, quest niet gehaald | Wat er ontbrak | "Opnieuw proberen" (`POST /quests/{id}/send`) |

- **Fouten:** controller offline bij versturen → "De controller is niet verbonden". Claude geeft geen bruikbaar antwoord → "Het verhaal kon niet worden gemaakt, probeer het later opnieuw".
- **Toegang:** speler en beheerder.

### #3 Verhaal

- **Route:** `/verhaal`
- **Doel:** eerdere hoofdstukken teruglezen.
- **Inhoud:** alle hoofdstukken onder elkaar (`GET /chapters`): nummer, titel, het begin van de tekst, en de quest met de status.
- **Acties:** een klik op een hoofdstuk opent #4.
- **Toestanden:** leeg → "Je avontuur moet nog beginnen" met een link naar #2.
- **Toegang:** speler en beheerder.

### #4 Hoofdstuk

- **Route:** `/verhaal/:id`
- **Doel:** één hoofdstuk lezen, met wat de speler ervoor deed.
- **Inhoud:** titel, tekst, de quest (instructie en type) en de pogingen met hun resultaat (`GET /chapters/{id}`).
- **Acties:** een klik op een poging opent #7.
- **Toegang:** speler en beheerder.

## Voor beheer

### #5 Speelveld

- **Route:** `/speelveld`
- **Doel:** het speelveld en de game-map maken en bijwerken (stroom A), in vier stappen (tabs). Het systeem doet voorstellen; alles is aan te passen.
- **Stap 1, Grenzen:**
  - adres zoeken boven de kaart (`GET /play-area/geocode?q=`, vanaf 3 tekens); een keuze zet de basis en verplaatst de kaart;
  - de basis is een versleepbare marker;
  - de veelhoek tekenen of wijzigen (Leaflet-Geoman), verplicht;
  - ondergrond: de PDOK-luchtfoto (te wisselen met OSM-tegels; de keuze blijft staan bij een andere stap);
  - de cirkel rond de basis met schuiven voor de straal (20–150 m) en de waarschuwingsmarge; de kaart toont de cirkel en de oranje rand live;
  - "Opslaan" (`PUT /play-area`), alleen zichtbaar bij een wijziging.
- **Stap 2, Erf:**
  - ondergrond: de PDOK-luchtfoto (te wisselen met OSM-tegels); *(sprint 3)* een eigen luchtfoto als laag, met uitlijnen;
  - een **palet** met de vaste onderdelen (boom, bomensingel, grasveld, verharding, tuin, water, speelplek, zand, schuur, pad, haag, hek, muur, sloot, beek), met icoon en Nederlandse naam;
  - een punt plaats je met een klik, een lijn of vlak teken je; daarna is elk onderdeel vrij te verschuiven en te vervormen, en heeft een boom een sleepbare kroonstraal;
  - een klik op een onderdeel opent een paneel met soort, label, "Nog controleren", "Vergrendeld" en verwijderen; een vergrendeld onderdeel kan niet vervormd, verschoven of verwijderd worden;
  - de rechtermuisknop opent een menu met alle functies: op een onderdeel vorm aanpassen, verplaatsen, (ont)grendelen, soort wijzigen, nog controleren, kopiëren en verwijderen; op een lege plek hier toevoegen, plakken, ongedaan maken en alles aanpassen of verplaatsen;
  - toetsen: Ctrl/⌘+Z ongedaan maken (tijdens tekenen: laatste punt weg), Ctrl/⌘+C en Ctrl/⌘+V kopiëren en plakken (op de muis), L (ont)grendelen, Delete verwijderen, Esc stoppen (menu, tekenen, aanpassen, selectie);
  - *(sprint 3)* "Luchtfoto scannen" geeft voorstellen (herkenbaar gemarkeerd), met "Alles accepteren" en "Voorstel weggooien".
- **Stap 3, Doelen:**
  - "Voorstel maken" (`POST /play-area/map/refresh`), met daarna de melding "N doelen voorgesteld";
  - doelen op de kaart als genummerde markers; slepen verplaatst een doel (geweigerd buiten de veelhoek, met een melding);
  - de lijst toont nummer, soort, naam, afstand en richting ("17 m NW"), bron, en een aan/uit-schakelaar; acties: hernoemen, soort wijzigen, verwijderen;
  - een eigen doel toevoegen met een klik op de kaart, een soort en een naam;
  - het erf staat als laag "Erf" op de kaart, aan en uit te zetten in de lagenknop.
- **Stap 4, Kaart:** de game-map (`GET /play-area/map.svg`) met ernaast de legenda en de doelenlijst, zoals `map.html` uit de brainstorm; een knop om `playfield.json` te downloaden.
- **Toestanden:** nog geen veelhoek → de uitleg "Teken eerst je speelveld" en de stappen 2–4 staan uit. OSM geeft niets terug → "Geen doelen gevonden; voeg zelf doelen toe" (lege lijst) of de toast "Geen nieuwe doelen gevonden". "Voorstel maken" kan tot een minuut duren. De PDOK-luchtfoto laadt niet → de melding "Luchtfoto niet beschikbaar" met OSM-tegels als ondergrond.
- **Opbouw:** compact; de kaart met het palet of de lijst ernaast vanaf 1024 px, eronder op een telefoon. De kaartstap gebruikt lucide-iconen en de app-fonts (geen emoji, geen externe fonts).
- **Toegang:** beheerder.

### #6 Rondjes

- **Route:** `/rondjes`
- **Doel:** alle rondjes buiten overzien.
- **Inhoud:** een tabel (`GET /outings`, gepagineerd): datum, duur, tijd buiten, aantal renstukken, de quest en gehaald of niet.
- **Acties:** een klik op een rij opent #7.
- **Toestanden:** leeg → "Nog geen rondjes; ga eerst naar buiten met de controller".
- **Toegang:** beheerder.

### #7 Rondje

- **Route:** `/rondjes/:id`
- **Doel:** een rondje in detail bekijken. Hiermee worden succescriteria 3 (tijd buiten) en 4 (rennen) gecontroleerd.
- **Inhoud** (`GET /outings/{id}`):
  - het resultaat per eis van de quest: gevraagd, gemeten en gehaald;
  - een tijdlijn per minuut met de activiteit (stil, lopen of rennen) en de buiten-score;
  - de renstukken met begin en duur.
- **Acties:** "Opnieuw berekenen" (`POST /outings/{id}/evaluate`).
- **Toestanden:** status `receiving` → "Stukken komen binnen (N ontvangen)", live bijgewerkt.
- **Toegang:** beheerder.

### #8 Instellingen

- **Route:** `/instellingen`
- **Doel:** de gegevens van de speler instellen die Claude in het verhaal gebruikt.
- **Inhoud:** naam en leeftijd (`GET /player`).
- **Acties:** "Opslaan" (`PUT /player`).
- **Toegang:** beheerder.

### #9 Apparaten (bestaat)

- **Route:** `/apparaten`, `/apparaten/:deviceId`
- **Doel:** de controller beheren, en de herkenning van rennen afstellen.
- **Tabs** op de detailpagina (sprint 4), te openen met `?tab=live`:
  - **Overzicht:** status, **Onderdelen** (per onderdeel van de controller de stand "Werkt", "Niet gevonden", "Fout" of "Nog testen", de laatste meting en de oorzaak; testknoppen voor led-ring en speaker), laatste meting, firmware, bord, IP-adres en opstartreden ("Normaal aangezet", "Teruggezet na mislukte update", …), commando's, logs, nieuw wachtwoord en verwijderen. Na een rollback (`reset_reason: ota_rollback`) een waarschuwing: "De laatste update startte niet goed op; de vorige versie draait weer".
  - **Live:** kies een duur (30/60/120/300 s) en frequentie (1/2/5/10 Hz) en start of stop live meekijken; een grafiek per meting (heap, PSRAM, RSSI, chiptemperatuur) over de laatste 60 s, met de werkelijke frequentie. **Ping** toont de laatste vijf vertragingen in ms. Live data wordt niet opgeslagen.
- **Nieuw:** een tab **Kalibratie** op de detailpagina. Daar kies je een label (rennen, lopen of stil) en een duur (10–60 s) en start je "Opnemen" (`POST /devices/{id}/recordings`). Daaronder staan de opnames als grafiek, met een download als CSV (`GET /devices/{id}/recordings?format=csv`).
- **Toestanden:** controller offline → "Start", "Ping" en "Opnemen" staan uit, met de uitleg "De controller is niet verbonden". Tijdens een OTA-update weigert de controller `live`: "De controller is bezig met bijwerken".
- **Toegang:** beheerder.

### Help (bestaat)

- **Route:** `/help`, `/help/:category/:slug`
- **Doel:** de hulpartikelen voor gebruikers.

## Stromen over de schermen

| Stroom | Schermen |
| :--- | :--- |
| A. Speelveld tekenen | #5 |
| B. Hoofdstuk en quest maken | #2 (terug te lezen in #3 en #4) |
| C. Buiten spelen en terugkomen | #2, met de details in #6 en #7 |
| Kalibratie van rennen | #9 |
