# Schermen

Elk scherm heeft een nummer (#1, #2, ...), zodat het bouwplan en de sprintverslagen ernaar kunnen verwijzen.

Er zijn twee soorten schermen: die voor de **speler** (groot, verhalend en kindvriendelijk) en die voor **beheer** (praktisch). De speler logt in met de code van zijn communicator (#10) en ziet alleen #2 en #11; de beheerder logt in met het wachtwoord (#1) en ziet alles (zie `05-api-en-toegang.md`).

De spelerschermen volgen de mockups in het canvas "Onboarding schermen" (https://claude.ai/artifact/AcxifNp9pjSyaUuSBrvXPw); per scherm staat welk artboard. Het verhaal erachter: `.docs/game-design/brainstorm/onboarding/besluit.md`.

Toestanden overal, tenzij hieronder anders staat: een skelet tijdens het laden, een foutmelding met de knop "Opnieuw" bij een fout, en een korte melding (toast) bij een geslaagde actie.

## Voor de speler

### #1 Inloggen (beheer)

- **Route:** `/inloggen`
- **Doel:** de beheerder vult het wachtwoord in. De speler logt nooit hier in, maar via de QR-code (#10).
- **Inhoud:** één wachtwoordveld.
- **Acties:** "Inloggen" (`POST /auth/login`), daarna naar #2, of naar de pagina die werd opgevraagd.
- **Toestanden:** bij een fout wachtwoord de melding "Wachtwoord onjuist"; na 10 foute pogingen binnen een minuut "Te veel pogingen, wacht een minuut". Dit scherm heeft geen navigatie.
- **Toegang:** iedereen. Staat de beveiliging lokaal uit, dan wordt dit scherm overgeslagen.

### #10 Communicator verbinden

- **Route:** `/c/:deviceId` (de QR-code op de communicator)
- **Artboard:** "1 · Inloggen" (en "0 · De communicator bij de vondst" voor het apparaat)
- **Doel:** het kind tikt de code van 4 cijfers onder de schroefdop en verbindt zo de communicator.
- **Inhoud:** links de communicator met de kop in de kleur van zijn `mode` (rood knipperend zolang hij `unlinked` is) en een ballon "De communicator zegt: 'Niet verbonden. Log in.'"; in het midden de titel "Communicator gevonden", de uitleg "Draai de schroefdop eraf. Tik de 4 cijfers in die je daar ziet." en vier codevakjes; rechts een cijferblok (0–9, Wis) en de knop "Verbinden" (uit tot er 4 cijfers staan). Bovenaan een pil met de verbinding ("Niet verbonden"). **Sinds de paneelstijl (schetsen 1b, sprint 6b) heeft #10 geen titel "Communicator gevonden" meer**; tests herkennen het scherm aan `data-testid="connect-view"`, niet aan een koptekst.
- **Acties:** "Verbinden" (`POST /auth/player-login`), daarna naar #2.
- **Toestanden:** foute code → de vakjes schudden en worden leeg, geen rode melding; 429 → "Wacht even en probeer het opnieuw"; onbekend apparaat → "Deze communicator kennen we niet. Vraag het aan wie je communicator bewaart." Onder de vakjes altijd: "Geen code? Vraag het aan wie je communicator bewaart."
- **Toegang:** iedereen.

### #2 Controlescherm (startscherm van de speler)

- **Route:** `/`
- **Artboards:** "2 · Controlescherm: energie laag, eerste opdracht" en "3 · Na het eerste rondje: Wian knippert online"
- **Doel:** het controlescherm van de communicator: hier ziet de speler de wachters, de berichten, de energie en de opdracht.
- **Inhoud** (`GET /console`, live via `/console/stream`):
  - **bovenbalk:** de verbinding ("Geen netwerk", "Verbinding zwak", later "Verbonden", uit `comm_energy` en of de communicator online is), de titel "Wachtersnet", de rang van de speler ("Nieuwe wachter") en een menu (Kaart, Uitloggen);
  - **links, Wachters:** vier avatars; offline grijs met alleen het element, online in de elementkleur met naam (als `revealed_at` gevuld);
  - **midden:** het videoscherm ("Beeldbericht": "Geen beeld", of ruis met "Beeldoproep van Wian… verbinding verbroken"); een rij meters (temperatuur, kompas, batterij) en lampjes (verbinding, beweging, plaats, licht, microfoon, camera), met een moersleuteltje bij "moet gerepareerd worden"; de berichten (nieuwste boven, met ▒ voor wat niet doorkwam, en onderschrift "bericht half doorgekomen");
  - **rechts:** de meter communicatie-energie (10 blokjes en een percentage), de knop "Kaart" (naar #11) en een actieknop.
- **Standen:**

| Stand | Wat de speler ziet | Actie |
| :--- | :--- | :--- |
| Net gekoppeld, eerste opdracht open | Melding "Energie laag! Communicatie-energie laag! Laad op door buiten te rennen." met de opdracht ("Ren 3 keer kort, telkens 20 tellen. Neem alleen je communicator mee.") | "Ik ga rennen!" sluit de melding |
| Opdracht open, melding gesloten | Actieknop toont de opdracht; tekst "Neem je communicator mee naar buiten" | Actieknop opent de opdracht opnieuw |
| Communicator buiten bereik (`waiting`) | "Wachten op de communicator…" met het laatste contact | |
| Log komt binnen (`receiving`, `sync.receiving`: een rondje is `receiving`) | Zandloper met "Log komt binnen…", "Je communicator vertelt wat hij buiten heeft gemeten." en het laatste contact; de melding blijft dicht | |
| Opdracht deels gehaald (`partial`) | De meter stijgt; melding "Deels gehaald!" ("Goed gedaan! Je communicator laadde op tot 25%. Er ontbreekt nog een stukje.") met de vervolgopdracht ("Nog 1 keer rennen! …") | "Ik ga rennen!" |
| Eerste contact (`first_contact`, zolang het bericht `onboarding_first_contact` ongelezen is) | Het maatje flitst een paar keer online en krijgt zijn naam, het videoscherm ruist ~3 s met "Beeldoproep van Wian… verbinding verbroken", daarna verschijnen het halve bericht (▒) en de knop; met `prefers-reduced-motion` direct de eindstand | "Verder opladen" markeert beide berichten gelezen |
| Verder opladen (`charging`, een opdracht uit de reeks) | Melding "Verder opladen" ("Laad je communicator verder op. Opdracht N van 3.") met de opdracht; de actieknop heet "Verder opladen" | "Ik ga naar buiten!" / "Ik ga rennen!" |
| Volledig opgeladen (`fully_charged`, 100% en geen opdracht) | Het heldere bericht van het maatje; rechts "Volledig opgeladen" ("Wian hoort je nu goed. Lees het nieuwe bericht.") | (wat daarna komt: sprint 8) |

- **Fouten:** de communicator is lang niet gezien → in de bovenbalk "Geen netwerk"; laden mislukt → de gewone foutmelding met "Opnieuw".
- **Toegang:** speler en beheerder (de beheerder ziet de beheerbovenbalk erboven).

### #11 Kaart van het erf

- **Route:** `/kaart`
- **Artboard:** "4 · Kaart van Overzij"
- **Doel:** het eigen erf zien, en hoe Overzij er op dezelfde plek uitziet.
- **Inhoud** (`GET /player-map`, `GET /play-area/map.svg`): de game-map **in kleur** met de basis ("Jouw basis") en de plekken; ernaast de uitleg "Dit is jouw erf. Overzij ligt op precies dezelfde plek. Kijk maar naar de beelden die de wachters sturen.", het "Laatste beeld uit Overzij" (grauw, met een kleur die meegroeit met de energie) en de lijst "Plekken" met afstand en richting ("De grote eik · 26 m noord").
- **Acties:** "Terug" naar #2.
- **Toestanden:** nog geen speelveld → "De kaart is nog niet klaar."
- **Toegang:** speler en beheerder.

### #3 Verhaal (na de onboarding)

> Komt pas na de onboarding; de verhaalvorm verschuift naar berichten van wachters op #2.

- **Route:** `/verhaal`
- **Doel:** eerdere hoofdstukken teruglezen.
- **Inhoud:** alle hoofdstukken onder elkaar (`GET /chapters`): nummer, titel, het begin van de tekst, en de quest met de status.
- **Acties:** een klik op een hoofdstuk opent #4.
- **Toestanden:** leeg → "Je avontuur moet nog beginnen" met een link naar #2.
- **Toegang:** speler en beheerder.

### #4 Hoofdstuk (na de onboarding)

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
- **Doel:** alle buiten-periodes overzien die de backend uit het log afleidde.
- **Inhoud:** een tabel (`GET /outings`, 20 per pagina, "Vorige"/"Volgende"): datum (met het apparaat), duur, tijd buiten, aantal renstukken, de quest en het resultaat ("Gehaald", "Deels (67%)", "Niet gehaald", "Geen opdracht", of de status). Op een telefoon vallen duur, tijd buiten en quest weg. Met `?device=<id>` alleen de rondjes van dat apparaat ("Alleen …", "Alle rondjes"); #9 linkt hierheen met "Rondjes van dit apparaat".
- **Acties:** een klik op een rij opent #7. Live: een nieuw of veranderd rondje (`outing` op `/devices/stream`) herlaadt de eerste pagina.
- **Toestanden:** leeg → "Nog geen rondjes; ga eerst naar buiten met de controller"; laden mislukt → foutmelding met "Opnieuw".
- **Toegang:** beheerder.

### #7 Rondje

- **Route:** `/rondjes/:id`
- **Doel:** een rondje in detail bekijken. Hiermee worden succescriteria 3 (tijd buiten) en 4 (rennen) gecontroleerd.
- **Inhoud** (`GET /outings/{id}`):
  - het resultaat per eis van de quest: gevraagd, gemeten en gehaald;
  - een tijdlijn per minuut met de activiteit (stil, lopen of rennen) en de buiten-score;
  - de renstukken met begin en duur.
  - kerncijfers: duur, tijd buiten, stappen en energie (`+20%`);
  - de tijdlijn als gestapelde balken (stil, lopen, rennen in seconden per minuut) met een lijn voor de buiten-score (vanaf 0,50 = buiten);
  - de renstukken met "telt mee" of "te kort".
- **Acties:** "Opnieuw berekenen" (`POST /outings/{id}/evaluate`, toast "Opnieuw berekend"; de energie verandert niet). "Rondjes" terug naar #6.
- **Toestanden:** status `receiving` → "Stukken komen binnen (N ontvangen)", live bijgewerkt (`/devices/stream`), en "Opnieuw berekenen" staat uit; zonder weer → "Zonder weergegevens berekend"; zonder opdracht → "Geen opdracht"; bestaat niet → "Dit rondje bestaat niet meer." met "Terug naar Rondjes"; een 409 bij opnieuw berekenen → toast "Dit rondje loopt nog. Wacht tot alle stukken binnen zijn."
- **Toegang:** beheerder.

### #8 Instellingen

- **Route:** `/instellingen`
- **Doel:** de gegevens van de speler instellen die Claude in het verhaal gebruikt.
- **Inhoud:** naam en leeftijd (`GET /player`); alleen te lezen: communicatie-energie, maatje en of de onboarding is gedaan.
- **Acties:** "Opslaan" (`PUT /player`); "Onboarding opnieuw starten" (`POST /player/reset-onboarding`, met bevestiging) om stroom D opnieuw te testen.
- **Toegang:** beheerder.

### #9 Apparaten (bestaat)

- **Route:** `/apparaten`, `/apparaten/:deviceId`
- **Doel:** de controller beheren, en de herkenning van rennen afstellen.
- **Tabs** op de detailpagina (sprint 4), te openen met `?tab=live`:
  - **Overzicht:** status, **Onderdelen** (per onderdeel van de controller de stand "Werkt", "Niet gevonden", "Fout" of "Nog testen", de laatste meting en de oorzaak; testknoppen voor led-ring en speaker), laatste meting, firmware, bord, IP-adres en opstartreden ("Normaal aangezet", "Teruggezet na mislukte update", …), commando's, logs, nieuw wachtwoord en verwijderen. Na een rollback (`reset_reason: ota_rollback`) een waarschuwing: "De laatste update startte niet goed op; de vorige versie draait weer".
  - **Live:** kies een duur (30/60/120/300 s) en frequentie (1/2/5/10 Hz) en start of stop live meekijken; een grafiek per meting (heap, PSRAM, RSSI, chiptemperatuur) over de laatste 60 s, met de werkelijke frequentie. **Ping** toont de laatste vijf vertragingen in ms. Live data wordt niet opgeslagen.
- **Nieuw (onboarding):** in Overzicht een blok **Koppeling**: de code van 4 cijfers (tonen, wijzigen met `PUT /devices/{id}/login-code`), de gekoppelde speler, de stand van de kop (`mode`) en "Ontkoppelen" (`POST /devices/{id}/unlink`). Zonder code: "Kies een code; zet hem onder de schroefdop".
- **Kompas (sprint 5b):** in Overzicht, onder Koppeling, een blok **Kompas**:
  - **Stand** (keuzelijst): "Uit", "Noorden" of "Doel van de opdracht" (`PUT /devices/{id}/compass`), met een korte uitleg per stand. In de stand "Doel van de opdracht" het huidige doel ("Wijst naar: Schuur (straal 10 m)") of "Geen opdracht met een doel".
  - **Koers** en **Afstand tot het doel** uit de laatste telemetrie of live-meting, met het tijdstip ("Nog geen koers ontvangen." zolang er niets is).
  - **Testopdracht:** plek (de plekken van het speelveld) en straal (5–30 m, standaard 10), "Testopdracht geven" (`POST /player/test-quest`; een open opdracht wordt afgebroken) en "Testopdracht stoppen" (`DELETE /player/test-quest`). Zonder gekoppelde speler staat het formulier uit met "Koppel eerst een speler aan deze communicator; dan kun je een testopdracht geven."; zonder plekken "Er zijn nog geen plekken. Voeg ze toe onder Speelveld."
  - **"Kompas kalibreren"** stuurt `calibrate_compass` met 20 s, met de uitleg "Draai de communicator 20 tellen in rondjes en achtjes."
  - Fouten: "Deze plek bestaat niet meer.", "Er is geen communicator gekoppeld.", "Dit apparaat bestaat niet meer."
- **Nieuw:** een tab **Kalibratie** op de detailpagina. Daar kies je een label (rennen, lopen of stil) en een duur (10–60 s) en start je "Opnemen" (`POST /devices/{id}/recordings`). Daaronder staan de opnames als grafiek, met een download als CSV (`GET /devices/{id}/recordings?format=csv`).
- **Toestanden:** controller offline → "Start", "Ping" en "Opnemen" staan uit, met de uitleg "De controller is niet verbonden". Tijdens een OTA-update weigert de controller `live`: "De controller is bezig met bijwerken".
- **Toegang:** beheerder.

### #12 Metingen

- **Route:** `/metingen` (tab Instellingen: `?tab=instellingen`), in het beheermenu tussen Rondjes en Apparaten
- **Doel:** alles wat de communicator meet, wat de backend daaruit afleidt en wat dat betekent voor het spel, op één tijdas; en de spelinstellingen bijstellen met een proefberekening.
- **Ontwerp:** [09-metingen.md](09-metingen.md), schets [`schetsen/metingen.html`](schetsen/metingen.html).
- **Inhoud:** tegels "Nu" (`GET /metrics/now`); de tijdlijn met de lagen Sensoren, Afgeleid en Spel en de kolom Hierna (`GET /metrics/timeline`), live via `/devices/stream`; tab Instellingen (`/settings/game`).
- **Acties:** periode kiezen (1 uur, Vandaag, 7 dagen, Alles, vorige/volgende, datum); banen in- en uitklappen; een klik op een rondje opent #7; "Proberen", "Opslaan" (met "Alleen nieuwe rondjes" of "Ook alle bestaande rondjes"), "Terugzetten" van een versie.
- **Toestanden:** geen data → "Nog geen metingen. Zet de communicator aan of start de simulator."; communicator offline → de tegel en de tijdlijn tonen het laatste contact; een rondje dat nog binnenkomt → gestippelde balk; proefberekening bezig → voortgang; een ongeldige waarde → uitleg bij het veld.
- **Opbouw:** compact; de tijdlijn scrolt horizontaal op een telefoon, de tegels stapelen.
- **Toegang:** beheerder.

### Help (bestaat)

- **Route:** `/help`, `/help/:category/:slug`
- **Doel:** de hulpartikelen voor gebruikers.

## Stromen over de schermen

| Stroom | Schermen |
| :--- | :--- |
| A. Speelveld tekenen | #5 |
| D. De vondst (onboarding) | #10 → #2 (→ #11) |
| C. Buiten spelen en terugkomen | #2, met de details voor de beheerder in #6 en #7 |
| B. Hoofdstuk en quest (na de onboarding) | #2 (terug te lezen in #3 en #4) |
| Kalibratie van rennen | #9 |
| Kompas uitproberen (testopdracht "Ga naar …") | #9 (de speler ziet de opdracht op #2) |
| Onboarding opnieuw testen | #8 |
| Metingen bekijken en spelinstellingen bijstellen | #12 (rondje in detail: #7) |
