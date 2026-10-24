# Gebruikers en stromen

## Rollen

In de proof-of-concept zijn er geen accounts en geen inlog. De app is open voor wie hem opent. Er is één beheerder en één speler.

| Rol | Wie | Wat ze met de applicatie doen |
| :--- | :--- | :--- |
| Beheerder | De ouder (ontwikkelaar) | Tekent het speelveld, beheert de plekken, koppelt de controller en volgt de resultaten |
| Speler | Eén kind (8–12 jaar) | Leest binnen het hoofdstuk en de quest, gaat met de controller naar buiten en bekijkt na terugkomst het resultaat |

Aannames: één speler met één verhaal en één controller. Meerdere spelers, accounts en rollen in de app komen pas na de PoC.

## Stromen

### A. Speelveld tekenen (rol: beheerder, één keer)

1. De beheerder opent "Speelveld" en ziet een kaart (OpenStreetMap). Zolang er geen grens is, staat die op het midden van Nederland; hij zoekt zijn adres op en de kaart gaat erheen.
2. Hij klikt een veelhoek rond bijvoorbeeld de tuin en de straat en slaat die op.
3. De app haalt de bruikbare plekken binnen de grens op uit OpenStreetMap (speeltuin, bankje, boom, pleintje) en toont ze als punten.
4. De beheerder zet plekken uit die hij niet wil gebruiken, of voegt een eigen plek toe ("de grote eik").

Uitzonderingen: OpenStreetMap geeft geen plekken terug, dan blijft het speelveld bruikbaar met alleen eigen plekken. De grens opnieuw tekenen vervangt de oude grens; plekken die er dan buiten vallen, worden uitgezet.

### B. Hoofdstuk en quest maken (rol: speler of beheerder, binnen)

1. De speler opent "Avontuur" en klikt "Nieuw hoofdstuk".
2. De backend vraagt Claude om een kort hoofdstuk plus één quest uit de vaste catalogus, en geeft daarbij de plekken uit het speelveld mee. Bijvoorbeeld: "Ren drie keer 20 seconden, en sta daarna 30 seconden stil bij het bankje".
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
