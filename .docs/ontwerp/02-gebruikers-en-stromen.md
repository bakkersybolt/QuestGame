# Gebruikers en stromen

## Rollen

Er zijn twee ingangen (besluit 2026-11-07, na het onboardingbesluit `.docs/game-design/brainstorm/onboarding/besluit.md`). Er is één beheerder en één speler.

| Rol | Wie | Hoe binnen | Wat ze met de applicatie doen |
| :--- | :--- | :--- | :--- |
| Beheerder | De ouder (ontwikkelaar) | Het wachtwoord (`APP_PASSWORD`) | Maakt het speelveld en de game-map, beheert de questdoelen, koppelt de communicator en volgt de resultaten; ziet alle schermen |
| Speler | Eén kind (8–12 jaar) | De code van 4 cijfers onder de schroefdop van zijn communicator | Ziet alleen de spelerschermen: het controlescherm en de kaart. Gaat met de communicator naar buiten en ziet daarna de energie en de berichten |

Waarom twee ingangen: een code van 4 cijfers is te raden, dus die mag geen toegang geven tot het speelveld (in feite het huisadres), de apparaten of de instellingen.

Aannames: één speler met één verhaal en één communicator. Meerdere spelers en accounts komen pas na de PoC.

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

### D. De vondst: de onboarding (rol: speler, één keer)

De opening uit het onboardingbesluit, met de schermen uit het canvas "Onboarding schermen" (https://claude.ai/artifact/AcxifNp9pjSyaUuSBrvXPw). Dit is het eerste deel dat de PoC test.

1. **Aanzetten.** Het kind vindt de communicator en draait de schroefdop eraf: daar zitten de aan/uit-knop en de code van 4 cijfers. Aangezet en nog niet gekoppeld knippert de kop **rood** en zegt de computerstem: "Niet verbonden. Log in."
2. **Scannen.** De QR-code op de zijkant opent de inlogpagina van precies deze communicator (`/c/<apparaat>`).
3. **Inloggen.** Het kind tikt de 4 cijfers en "Verbinden". De speler is nu aan deze communicator gekoppeld. De kop wordt **rustig grijs met een zwak gouden randje** en de stem zegt: "Verbonden. Energie laag."
4. **Het controlescherm.** Vier wachters als avatar, zonder naam, alleen element en "offline". De meter communicatie-energie staat op **5%**. Een melding: "Communicatie-energie laag! Laad op door buiten te rennen." met de vaste eerste opdracht: **3 keer kort rennen, telkens 20 tellen** (`run_intervals`). Deze opdracht komt van de communicator zelf, niet van Claude.
5. **Op pad.** Het kind tikt "Ik ga rennen!" en gaat met alleen de communicator naar buiten. Er is geen start- of stopknop: de communicator logt continu en de backend knipt het rondje achteraf uit het log (sprint 6; de duimknop heeft geen functie, open vraag `knop-op-controller`).
6. Verder met stroom C.

Uitzonderingen:

- **Foute code:** de vakjes schudden en worden leeg; geen rode foutmelding. Hooguit 10 pogingen per minuut, daarna "Wacht even en probeer het opnieuw".
- **Communicator offline bij het inloggen:** inloggen lukt gewoon (de code staat in de backend). De kop wordt grijs zodra de communicator weer online is.
- **Al gekoppeld:** scant het kind later opnieuw, dan gaat hij na de code direct naar het controlescherm.

### B. Hoofdstuk en quest maken (rol: speler of beheerder, binnen)

> **Na de onboarding.** Deze stroom begint pas als stroom D en het eerste rondje achter de rug zijn. De verhaalvorm verschuift van hoofdstukken naar berichten van wachters op het controlescherm; dat werken we uit als de onboarding staat.

1. De speler opent "Avontuur" en klikt "Nieuw hoofdstuk".
2. De backend vraagt Claude om een kort hoofdstuk plus één quest uit de vaste catalogus, en geeft daarbij de questdoelen uit het speelveld mee (soort, naam, afstand en richting vanaf de basis; geen coördinaten). Bijvoorbeeld: "Ren drie keer 20 seconden, en sta daarna 30 seconden stil bij het bankje".
3. Het hoofdstuk en de quest staan op het scherm.
4. De speler klikt "Stuur naar controller". De quest gaat als commando naar de controller, die hem bevestigt.

Uitzonderingen: de controller is niet verbonden bij versturen, dan volgt een melding en kan de speler het later opnieuw proberen. De backend controleert de quest van Claude tegen de catalogus. Is die ongeldig, dan vraagt hij hooguit twee keer opnieuw en toont daarna een melding. Er kan maar één quest tegelijk openstaan.

### C. Buiten spelen en terugkomen (rol: speler)

1. De speler gaat met alleen de communicator naar buiten. De communicator logt continu beweging, buiten-signalen en tijd; een rondje begint bij de eerste buitenminuut.
2. Terug thuis maakt de communicator weer verbinding met de wifi en stuurt zijn log in stukken naar de backend. Het controlescherm toont dan "Log komt binnen…".
3. De backend berekent hoelang de speler buiten was en hoe vaak en hoelang hij heeft gerend. Het rondje is af na 5 binnenminuten op rij (of als er na meer dan 2 binnenminuten weer een buitenminuut komt).
4. **Energie naar rato:** elk gemeten renstuk dat aan de opdracht voldoet levert communicatie-energie op. Bij de eerste opdracht gaat de meter bij 3 van 3 van 5% naar **35%**.
5. **Het eerste contact** (zodra de meter 35% haalt): het maatje (in de herfst Wian) knippert een paar keer **online** en krijgt zijn naam, het videoscherm ruist even ("Beeldoproep van Wian… verbinding verbroken"), en er komt een **vast, half leesbaar bericht** binnen. De kop van de communicator flitst 4× in de kleur van het maatje (`signal`), als hij online is.
6. **Verder opladen:** na "Verder opladen" volgt een vaste reeks tot 100%, elke stap pas als de vorige gehaald is: 10 minuten buiten blijven (+25, 60%), 30 tellen stilstaan (+15, 75%), 4× 20 tellen rennen (+25, 100%). Bij 100% komt een helder bericht van het maatje ("Volledig opgeladen") en geen nieuwe opdracht; het verhaal daarna is sprint 8.

Uitzonderingen:

- **Opdracht deels gehaald:** de meter stijgt een stukje, en er verschijnt een vervolgopdracht voor wat ontbrak (bijv. "nog 1× rennen"). Nooit dezelfde opdracht opnieuw (falen-besluit). Wian meldt zich pas als de 35% gehaald is.
- **Communicator synchroniseert niet:** het controlescherm toont "Wachten op de communicator…" met het tijdstip van het laatste contact.
- **Niets gehaald** (fractie 0): geen energie, de opdracht blijft open.
- **Verbinding valt weg tijdens het versturen:** de communicator stuurt de rest de volgende keer; niets gaat verloren.
- De details per rondje (tijdlijn, renstukken) ziet alleen de beheerder.

Aanname: in de PoC beoordeelt de backend het resultaat met vaste regels (gemeten tegenover gevraagd). Claude verwerkt het resultaat nog niet in het verhaal; dat hoort bij het verhaalgeheugen, na de PoC.
