---
name: brainstorm-architect
description: "Ontwerpsessie in rondes die het doel, de gebruikers, het datamodel, de API en bij een frontend de schermen van de applicatie uitdiept en vastlegt in .docs/ontwerp/ (één bestand per onderdeel) en .docs/sprints/overzicht.md. Gebruik direct na /init-project, of wanneer de gebruiker de applicatie wil uitdenken, het ontwerp wil aanscherpen of een eerder gestarte ontwerpsessie wil hervatten."
---

# Brainstorm-architect

Dit is een ontwerpsessie. Schrijf in deze skill geen applicatiecode: de uitkomst is een ontwerp waar de gebruiker akkoord op heeft gegeven, zodat de structuur van frontend en backend vaststaat voordat er gebouwd wordt. Neem er de tijd voor; een uur aan vragen bespaart dagen aan ombouwen.

## Voorbereiding

1. Bestaat `.docs/ontwerp/README.md` al? Lees het en ga verder bij de eerste ronde die onder "Voortgang" niet is afgevinkt. Vat eerst in een paar zinnen samen wat al vaststaat.
2. Bestaat het nog niet? Kopieer de map [references/ontwerp/](references/ontwerp/README.md) uit deze skillmap naar `.docs/ontwerp/`. Het ontwerp staat bewust in losse bestanden: een agent die aan het datamodel werkt, leest alleen `04-datamodel.md` en niet het hele ontwerp.

| Ronde | Bestand in `.docs/ontwerp/` |
| :--- | :--- |
| 1. Doel | `01-doel.md` |
| 2. Gebruikers en stromen | `02-gebruikers-en-stromen.md` |
| 3. Hardware en koppeling | `03-hardware-en-koppeling.md` |
| 4. Datamodel | `04-datamodel.md` |
| 5. API en toegang | `05-api-en-toegang.md` |
| 6. Schermen | `06-schermen.md` |
| 7. Navigatie en uitstraling | `07-navigatie-en-uitstraling.md` |
| 8. Randvoorwaarden en scope | `08-randvoorwaarden-en-scope.md` |
| 9. Bouwvolgorde | `.docs/sprints/overzicht.md` (sjabloon: [references/sprints-overzicht.md](references/sprints-overzicht.md)) |

3. Lees `CLAUDE.md` voor de gekozen stack.

## Zo voer je het gesprek

- **Eén vraag tegelijk.** Wacht op het antwoord voordat je de volgende stelt.
- **Doe steeds een voorstel.** Leid uit wat je al weet een concreet antwoord af en leg dat voor, zodat de gebruiker alleen hoeft te corrigeren. Vanaf ronde 4 stel je zelf het ontwerp voor op basis van de eerdere rondes.
- **Vraag door bij vage antwoorden.** "Gebruiksvriendelijk" of "beheer van klanten" is geen antwoord waar je op kunt bouwen. Vraag naar een voorbeeld: wie doet wat, en wat ziet die persoon daarna?
- **Benoem aannames.** Vul je zelf iets in, zeg dat dan en noteer het in het bestand van die ronde. Een vraag die de gebruiker nu niet kan beantwoorden en die later het bouwen blokkeert, leg je vast in `.docs/open-vragen/` volgens de skill `open-vragen`; ga daarna verder met een voorlopige aanname.
- **Houd de eerste versie klein.** Stel bij elke wens de vraag of die in de eerste versie moet. Wat afvalt komt in ronde 8 onder "buiten scope".

Sluit elke ronde zo af:

1. Geef een samenvatting van wat is besloten.
2. Vraag of het klopt en verwerk correcties.
3. Schrijf de ronde weg in het bijbehorende bestand in `.docs/ontwerp/` en vink hem af in `.docs/ontwerp/README.md` onder "Voortgang". Doe dit direct, niet pas aan het einde: zo gaat er niets verloren als de sessie wordt onderbroken.
4. Houd elk bestand over één onderwerp. Wordt een bestand erg lang (bijv. een datamodel met veel entiteiten), splits het dan in een submap (`04-datamodel/<entiteit>.md`) en verwijs ernaar vanuit het hoofdbestand.

## Ronde 1: Doel

Begin hier, ook als de gebruiker meteen over schermen of tabellen wil praten. Zonder helder doel valt niet te bepalen wat in de eerste versie hoort.

- **Het idee:** wat wil de gebruiker maken, in eigen woorden?
- **Het probleem:** welk probleem lost het op, en voor wie? Hoe wordt dat nu opgelost, en wat is daar mis mee?
- **Succes:** wanneer is de applicatie geslaagd? Vraag door tot het toetsbaar is: "een monteur meldt een storing in minder dan een minuut" in plaats van "het werkt prettig".

Sluit af door het doel in drie zinnen in je eigen woorden terug te geven: wat het is, voor wie, en waaraan je ziet dat het werkt. Ga pas verder als de gebruiker dat bevestigt.

Schrijf na akkoord ook een korte sectie "Doel & scope" in `CLAUDE.md`, met het doel in twee of drie zinnen en de regel dat het volledige ontwerp in `.docs/ontwerp/` staat. Zet het ontwerp zelf daar niet in: dat bestand wordt elke sessie geladen.

## Ronde 2: Gebruikers en stromen

- **Rollen:** welke soorten gebruikers zijn er, en wat onderscheidt ze?
- **Stromen:** wat doet elke rol het vaakst? Werk de twee of drie belangrijkste stromen stap voor stap uit: waar begint de gebruiker, wat vult hij in, wat ziet hij daarna?
- **Uitzonderingen:** wat gebeurt er als iets ontbreekt, dubbel is of wordt afgekeurd?

De stromen zijn de basis voor alles wat volgt. Een entiteit of scherm dat in geen enkele stroom voorkomt, hoort waarschijnlijk niet in de eerste versie.

## Ronde 3: Hardware en koppeling

De basis staat al en werkt: ESP32-firmware in C++ (`firmware/`), de MQTT-broker, accounts per apparaat, het contract (`contract/messages.json`) met een voorbeeldmeting en het commando `blink`, instellen via USB en een BLE-module die nog uit staat. Lees `docs/onderdelen/koppeling.md` voordat je begint. Deze ronde bepaalt wat de hardware moet doen en wat daarvoor bovenop de basis nodig is. Doe per onderwerp een voorstel op basis van de stromen uit ronde 2.

- **Hardware-stack:** welk ESP32-type (gewone ESP32, S3, C3) en een ontwikkelbord of een eigen printplaat? Welke sensoren en actuatoren, met welke aansluiting (I2C, SPI, GPIO, analoog)? Netstroom of batterij? Bij een batterij slaapt het apparaat (deep sleep): het is dan niet altijd bereikbaar voor commando's. Waar hangt het: binnen, buiten, wifi-bereik?
- **Koppeling:** hoeveel apparaten, en waar? Alleen in het eigen netwerk, of verspreid via internet (dan in productie via `wss://`)? Is wifi met MQTT genoeg, of is ook BLE nodig? Wie stelt een apparaat in, en hoe:
  - via USB met `tools/provision_device.py` (standaard, voor de ontwikkelaar);
  - via BLE vanaf een telefoon of de browser (voor eindgebruikers; Web Bluetooth werkt niet op de iPhone);
  - via een wifi-instelpagina op het apparaat zelf (zit niet in de basis; wordt een eigen plak).
  Leg het besluit over BLE vast. Kies je BLE, dan zet de skill `device-koppeling` de module aan in een plak.
- **Functies:** wat meet het apparaat (welke waarden, eenheid, hoe vaak, hoe nauwkeurig)? Wat stuurt het aan (welke commando's, met welke argumenten en grenzen)? Wat beslist het apparaat zelf (bijv. een drempel) en wat de backend? Hoe snel moet een commando aankomen?
- **Zonder verbinding:** wat doet het apparaat als wifi of de broker wegvalt? Metingen bewaren en later sturen, of laten vallen? In welke veilige stand gaan de actuatoren?
- **Updates:** nieuwe firmware via USB (`appcreator flash`) of via de lucht (OTA)? OTA zit niet in de basis en wordt een eigen plak.
- **Fouten en veiligheid:** wat als een commando twee keer of te laat aankomt? Welke grenzen mag een commando nooit overschrijden, ook niet als de backend het vraagt?

Schrijf het resultaat in `03-hardware-en-koppeling.md`, met onder "Contractwijzigingen" welke metingen, commando's en foutcodes erbij komen. Pas het contract zelf nog niet aan: dat gebeurt per plak met de skill `device-koppeling`. Controleer ook of elke stap uit ronde 2 die met hardware te maken heeft, een meting of commando heeft.

## Ronde 4: Datamodel

Stel zelf een datamodel voor op basis van de stromen en loop het na:

- **Entiteiten en velden:** naam, type, verplicht of optioneel, uniek?
- **Relaties:** wat hoort bij wat (één-op-veel, veel-op-veel)? Wat gebeurt er met gekoppelde records als iets wordt verwijderd?
- **Statussen:** welke statussen kent een record, en welke overgangen zijn toegestaan?
- **Historie:** moet bewaard blijven wie iets heeft gewijzigd en wanneer?

Controleer het model tegen de stromen uit ronde 2: kan elke stap met deze velden worden uitgevoerd?

De tabellen `devices`, `telemetry` (metingen als JSON per bericht) en `commands` bestaan al (`backend/app/models/device.py`). Bespreek wat erbij komt: hoort een apparaat bij een gebruiker of een locatie? Moeten metingen ook per veld doorzoekbaar zijn (een eigen tabel), en hoe lang blijven ze bewaard (`TELEMETRY_KEEP_DAYS`)?

## Ronde 5: API en toegang

- **Inloggen:** moeten gebruikers inloggen? Hoe krijgen ze een account?
- **Endpoints:** stel per entiteit de endpoints voor (lijst, detail, aanmaken, wijzigen, verwijderen) en schrap wat geen stroom nodig heeft. Voeg acties toe die geen gewone CRUD zijn, zoals "goedkeuren".
- **Rechten:** wie mag welk endpoint aanroepen, en mag een gebruiker alleen eigen records zien?
- **Lijsten:** waar is zoeken, filteren, sorteren of pagineren nodig?
- **Apparaten:** de endpoints onder `/api/v1/devices` (aanmaken, metingen, commando's, live via WebSocket) bestaan al. Wie mag apparaten aanmaken, verwijderen en commando's sturen?

## Ronde 6: Schermen

Stel een lijst van schermen voor op basis van de stromen en werk elk scherm uit:

- **Route en doel:** op welk adres staat het, en waarvoor komt de gebruiker hier?
- **Inhoud:** welke gegevens staan erop, en uit welk endpoint komen ze?
- **Acties:** wat kan de gebruiker doen, en wat gebeurt er daarna?
- **Toestanden:** wat ziet de gebruiker als er nog niets is, tijdens het laden en bij een fout?
- **Toegang:** welke rollen mogen het scherm zien?

Controleer dat elke stroom uit ronde 2 van begin tot eind over deze schermen loopt.

## Ronde 7: Navigatie en uitstraling

- **Navigatie:** hoe komt de gebruiker van scherm naar scherm? Een zijbalk, een bovenbalk, of alleen links tussen pagina's?
- **Startpunt:** wat ziet een gebruiker direct na het inloggen of openen?
- **Uitstraling:** welke sfeer en welk kleurenpalet? Vraag naar een voorbeeld van een applicatie die de gebruiker mooi vindt.
- **Apparaten:** wordt het vooral op een telefoon, een tablet of een desktop gebruikt?

Leg na akkoord de uitstraling direct vast in code met de skill `design-system` (modus "Uitstraling vastleggen"): die vult de design tokens en `design-rules.md`, zodat elk scherm dat later gebouwd wordt dezelfde stijl volgt.

## Ronde 8: Randvoorwaarden en scope

- **Koppelingen:** zijn er externe systemen, API's of e-mail waarmee de applicatie moet werken?
- **Omvang:** hoeveel gebruikers en records worden verwacht?
- **Gegevens:** worden er persoonsgegevens of andere gevoelige gegevens opgeslagen?
- **Buiten scope:** loop alle wensen langs die in eerdere rondes zijn uitgesteld en leg vast wat uitdrukkelijk niet in de eerste versie komt.

## Ronde 9: Bouwvolgorde

Verdeel de eerste versie in Slices. Een Slice is één functie die van database tot scherm werkt en die de gebruiker kan uitproberen.

- Begin met de kleinste Slice die de kern van de belangrijkste stroom laat zien.
- Plan inloggen vroeg als andere Slices ervan afhangen.
- Bij hardware: een plak gaat van sensor of actuator tot scherm. Bouw hem eerst met de simulator (`tools/simulate_device.py`), dan in de firmware; de gebruiker test hem op het apparaat. Zet per plak de contractwijziging erbij.
- Houd Slices klein: liever acht kleine dan drie grote.

- Groepeer de plakken in sprints van twee tot vier plakken die samen een afgerond geheel vormen (`sprint-<nr>-<onderwerp>`, bijv. `sprint-1-basis`).

Schrijf de volgorde na akkoord naar `.docs/sprints/overzicht.md`, volgens [references/sprints-overzicht.md](references/sprints-overzicht.md). De sprintmappen zelf maakt de skill `sprint-plan` aan bij het voorbereiden van elke sprint.

## Afronden

1. Lees alle bestanden in `.docs/ontwerp/` na op tegenstrijdigheden tussen de rondes en los die met de gebruiker op.
2. Loop `.docs/open-vragen/` langs: wat moet nu worden beslist, en wat kan wachten?
3. Vervang de inleidende alinea van `README.md` door het doel. Laat de installatie- en startinstructies staan.
4. Meld dat het ontwerp klaar is en dat het bouwen per sprint begint met `/sprint-plan`. Voor één losse plak buiten een sprint is er `/feature-builder`.
