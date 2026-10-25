# Gebruikers en stromen

## Rollen

In de proof-of-concept zijn er geen accounts en geen inlog. De app is open voor wie hem opent. Er is één beheerder en één speler.

| Rol | Wie | Wat ze met de applicatie doen |
| :--- | :--- | :--- |
| Beheerder | De ouder (ontwikkelaar) | Maakt het speelveld en de game-map, beheert de questdoelen, koppelt de controller en volgt de resultaten |
| Speler | Eén kind (8–12 jaar) | Leest binnen het hoofdstuk en de quest, gaat met de controller naar buiten en bekijkt na terugkomst het resultaat |

Aannames: één speler met één verhaal en één controller. Meerdere spelers, accounts en rollen in de app komen pas na de PoC.

## Stromen

### A. Speelveld en game-map maken (rol: beheerder, één keer, daarna bijwerken)

De kaart wordt in twee lagen gemaakt (uitgewerkt in de brainstorm `.docs/game-design/brainstorm/map-creator/`): een ruwe laag uit OpenStreetMap en een gedetailleerde laag van het eigen erf. Het systeem doet steeds een voorstel; de beheerder kan alles aanpassen.

1. **Grenzen.** De beheerder opent "Speelveld" en zoekt zijn adres (PDOK, reserve Nominatim). Het adrespunt wordt de **basis** (een versleepbare marker). Hij tekent de **veelhoek**: de harde spelgrens, verplicht. Rond de basis ligt een **cirkel** met een straal (standaard 50 m) en een waarschuwingsmarge (standaard 10 m): de meetgrens voor de controller.
2. **Ruwe laag.** "Voorstel maken" haalt OpenStreetMap op rond de basis (gebouwen, wegen, sloten, hagen, groen, bomen) en zoekt het basisgebouw. Daaruit volgt een voorstel van questdoelen (hooguit 20, alleen binnen de veelhoek).
3. **Erf intekenen.** Op de PDOK-luchtfoto zet de beheerder onderdelen uit een vast palet op de kaart (boom, bomensingel, grasveld, pad, haag, schuur, …) en verschuift of vervormt ze vrij. Een onderdeel kan "Nog controleren" krijgen. *(Sprint 3:)* Is de luchtfoto niet bruikbaar, dan uploadt hij een eigen luchtfoto en legt die op de goede plek. Het systeem kan een luchtfoto scannen (Claude) en stelt dan onderdelen voor, die hij aanpast, accepteert of weggooit.
4. **Doelen.** Elk questdoel (voorgesteld of eigen) is te verslepen, te hernoemen, van soort te veranderen, uit te zetten en te verwijderen. Elk doel toont nummer, afstand en richting vanaf de basis.
5. **Kaart.** De app tekent een game-map in schetsstijl: verduisterd buiten de veelhoek, de cirkel met waarschuwingsrand, de basis, genummerde doelen, kompas en schaalbalk.

Uitzonderingen:

- Een doel buiten de veelhoek kan niet: toevoegen of verslepen buiten de veelhoek wordt geweigerd. Een nieuwe veelhoek zet doelen die erbuiten vallen uit.
- OpenStreetMap geeft niets terug: het speelveld blijft bruikbaar met het eigen erf en eigen doelen.
- "Voorstel maken" opnieuw overschrijft geen doelen die de beheerder heeft aangepast, en brengt verwijderde OSM-doelen niet terug.
- Geen basisgebouw gevonden: de basis is dan alleen het adrespunt.

### B. Hoofdstuk en quest maken (rol: speler of beheerder, binnen)

1. De speler opent "Avontuur" en klikt "Nieuw hoofdstuk".
2. De backend vraagt Claude om een kort hoofdstuk plus één quest uit de vaste catalogus, en geeft daarbij de questdoelen uit het speelveld mee (soort, naam, afstand en richting vanaf de basis; geen coördinaten). Bijvoorbeeld: "Ren drie keer 20 seconden, en sta daarna 30 seconden stil bij het bankje".
3. Het hoofdstuk en de quest staan op het scherm.
4. De speler klikt "Stuur naar controller". De quest gaat als commando naar de controller, die hem bevestigt.

Uitzonderingen: de controller is niet verbonden bij versturen, dan volgt een melding en kan de speler het later opnieuw proberen. De backend controleert de quest van Claude tegen de catalogus. Is die ongeldig, dan vraagt hij hooguit twee keer opnieuw en toont daarna een melding. Er kan maar één quest tegelijk openstaan.

### C. Buiten spelen en terugkomen (rol: speler)

1. De speler pakt de controller en gaat naar buiten. De controller logt beweging, buiten-signalen en tijd.
2. Terug thuis maakt de controller weer verbinding met de wifi en stuurt zijn log naar de backend.
3. De backend berekent hoelang de speler buiten was en hoe vaak en hoelang hij heeft gerend.
4. Op het scherm verschijnt het resultaat, bijvoorbeeld: "22 minuten buiten, 3× gerend (18, 24 en 21 s), quest gehaald ✅". Daarna kan het volgende hoofdstuk.

Uitzonderingen:

- **Quest niet gehaald:** het resultaat toont wat ontbrak, en de speler kan de quest opnieuw proberen.
- **Controller synchroniseert niet:** de app toont "wachten op controller" met het tijdstip van het laatste contact.

Aanname: in de PoC beoordeelt de backend het resultaat met vaste regels (gemeten tegenover gevraagd). Claude verwerkt het resultaat nog niet in het verhaal; dat hoort bij het verhaalgeheugen, na de PoC.
