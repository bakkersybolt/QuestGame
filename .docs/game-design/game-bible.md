# Game bible: QuestGame

De vaste bron van waarheid voor **gameplay, wereld en verhaal**. Techniek staat in [`../ontwerp/`](../ontwerp/README.md); dit document gaat over hoe het spel voelt en wat het vertelt. Besluiten uit [`brainstorm/`](brainstorm/) worden hier samengevat zodra ze vastliggen; uitgewerkte thema's staan in [`design-docs/`](design-docs/README.md). De werkwijze staat in [`README.md`](README.md).

> Status: eerste versie (2026-10-25). Wat al besloten is staat erin; wat nog open is staat onder "Nog te bepalen".

## Het spel in één zin

Binnen lees je een hoofdstuk van een doorlopend avontuur en krijg je een quest; buiten, zonder telefoon, voer je die uit met je controller; terug thuis bepaalt wat je echt deed hoe het verhaal verdergaat.

## Speler en doelgroep

- Kinderen van ongeveer **8 tot 12 jaar**, in eerste instantie de eigen kinderen.
- **Uitnodigend, niet kinderachtig.** Een quest voelt als een missie die je ontvangt.
- Het verhaal wordt binnen gelezen, op tablet of laptop. Teksten zijn kort genoeg om in één keer te lezen.

## De kernlus

1. **Binnen:** de speler opent "Avontuur" en krijgt een nieuw hoofdstuk met één quest.
2. **Versturen:** de quest gaat naar de controller.
3. **Buiten:** de speler gaat met alleen de controller naar buiten en voert de quest uit.
4. **Terug:** de controller synchroniseert; de backend beoordeelt het resultaat.
5. **Resultaat:** gehaald → het volgende hoofdstuk kan. Niet (helemaal) gehaald → het bericht is half doorgekomen; de opgewekte energie telt, en het volgende hoofdstuk geeft een aansluitende vervolgopdracht (nooit dezelfde opdracht opnieuw). **Het resultaat bepaalt het verhaal, en het verhaal gaat altijd door.**

Na de PoC: het spel gaat na elk hoofdstuk **op slot** tot de quest buiten is gedaan, en Claude verwerkt wat de speler buiten deed in het vervolg (**verhaalgeheugen**).

## Wat een quest kan zijn

Een quest moet altijd **meetbaar** zijn door de controller. Claude kiest alleen uit de vaste catalogus. **Het verhaal is leidend:** vraagt een idee een nieuwe meetmogelijkheid, dan beslissen we of de techniek wordt aangepast of uitgebreid (de elektronica ligt nog niet vast).

| Quest-type | Wat de speler doet | Grenzen | Element |
| :--- | :--- | :--- | :--- |
| `run_intervals` | Een paar keer kort rennen | 1–5 keer, 10–60 s | Vuur (vuurrood) |
| `stand_still` | Stilstaan, eventueel bij een plek | 10–120 s | IJs (ijsblauw) |
| `be_outside` | Een tijd buiten zijn | 5–60 min | Natuur (jadegroen) |

Elke wachter brengt een eigen **familie opdrachten** mee (zie [`design-docs/quests.md`](design-docs/quests.md)). Later mogelijk (na de PoC): rennen van A naar B (GPS), stilstaan op een bepaalde plek, springen (element wind), fotoquests (camera).

## De speelwereld is het echte erf

- Het speelveld is de eigen tuin en directe omgeving, binnen een getekende grens.
- Quests gebruiken echte **questdoelen**: "de grote eik, 26 m noord", "het bankje", "de schuur". Claude krijgt alleen soort, naam, afstand en richting vanaf de basis.
- **Huizen van buren** krijgen nooit een rol of label in het verhaal.

## Het verhaal

Uitgewerkt in [`design-docs/verhaal.md`](design-docs/verhaal.md).

- De speler **vindt** een mysterieuze **communicator** (de controller). Die was bedoeld voor een **nieuwe wachter in opleiding** in Overzij, maar belandde door de Grauwte bij de speler. Zo wordt de speler zelf **de nieuwe wachter**, en de vier wachters zijn zijn **opleiders** (jong, een stap verder). Een **QR-code** op de zijkant leidt naar de inlogpagina; onder de schroefdop staat een **code van 4 cijfers**. De opening tot en met de eerste opdracht staat in [`brainstorm/onboarding/besluit.md`](brainstorm/onboarding/besluit.md). Het apparaat zelf (een stevige staaf met gloeiende lantaarnkop, draairing en duimknop) staat in [`design-docs/communicator.md`](design-docs/communicator.md).
- Via de communicator komt een **wachter** uit de parallelle wereld **Overzij** in contact met hem. Overzij ligt op dezelfde plek als het erf en is gehuld in de **Grauwte**: alles is grijs en de vier wachters slapen: **Firo** (vuur), **Wian** (wind), **Ysa** (ijs) en **Nera** (water).
- **Het grote verhaal:** de vier wachters hebben de vijfde en sterkste wachter, **Elra** (natuur), vergeten en buitengesloten. Daarom heeft die Overzij grijs gemaakt. De speler maakt de wachters een voor een wakker, **in de volgorde van de echte jaargetijden**: de wachter van het jaargetijde waarin hij begint is het **maatje** (voor de eerste speler, die in de herfst start: Wian). Hij brengt hun energie in balans en brengt zo de **kleur terug** in Overzij. De kaart van het erf is gewoon in kleur (onze wereld); de Grauwte zie je in de **beelden en foto's uit Overzij**, die grijs beginnen en steeds kleuriger worden. Aan het eind zoeken en helpen ze samen de natuurwachter. **Nooit bevechten**, altijd helpen en vinden. Uitgewerkt in [`brainstorm/grote-verhaal/besluit.md`](brainstorm/grote-verhaal/besluit.md).
- In onze wereld zijn **antwoorden** te vinden die kunnen helpen. De speler wekt buiten **energie** op door te bewegen (de elementen, een voor een ontdekt), zoekt antwoorden op het erf en stuurt die binnen door.
- De speler is **zichzelf**, met een **titel of rang die meegroeit**. Het verhaal wordt **ontdekt**: het wordt steeds duidelijker en specifieker.
- **Rust is het ritme:** de communicator moet opladen (virtuele batterij) en de speler wacht op een reactie. De ouder stelt de speeltijd in.
- **Beloning:** een titel of rang, kleur die terugkomt, een **logboek van Overzij** en een **communicator die stap voor stap functies vrijspeelt**. Uitgewerkt in [`design-docs/voortgang-en-beloning.md`](design-docs/voortgang-en-beloning.md).
- Af en toe, als verhaalmoment, een korte **vaardigheidsuitdaging** binnen (snel typen, een volgorde-puzzel).
- **Seizoenen met een rode draad:** elk seizoen duurt ongeveer een maand (± 30 opdrachten), met een eigen doel en finale. Het grote mysterie over de kracht loopt erdoorheen. Seizoen 1 heet "Het signaal". Uitgewerkt in [`design-docs/verhaalstructuur.md`](design-docs/verhaalstructuur.md).

## Toon en uitstraling

- **Episch avontuur**, geïnspireerd door de sfeer van LEGO Ninjago (elementen, goud) en World of Warcraft (oude fantasywereld, brons en perkament). **Inspiratie, geen kopie**: geen namen, figuren of logo's daaruit.
- **Visuele stijl "Runen van Overzij"** (2026-10-28): een oude, warme wereld van brons, steen, leer, perkament en runen, met heldere elementkleuren. Stoere, vriendelijke wachters met groot hoofd en grote handen. De Grauwte is in beeld letterlijk grijs; wat de speler bevrijdt, krijgt kleur terug. Goud staat voor beloning en "quest gehaald". Alles staat in [`design-docs/GQ-stijlgids.md`](design-docs/GQ-stijlgids.md).
- **Schermen van de communicator** (2026-11-12): realistisch, als een **controlepaneel van licht, versleten metaal** met ingebouwde schermen, wijzerplaten, lampjes en alleen fysieke knoppen; de kaart staat op een ouderwets beeldscherm. Zie de stijlgids (versie 1.1) en [`brainstorm/onboarding/besluit.md`](brainstorm/onboarding/besluit.md).
- Elk element heeft een vaste kleur: vuur vuurrood, wind lavendel, ijs ijsblauw, water waterblauw, natuur bladgroen.
- **Vier elementen, één per jaargetijde, plus natuur:** vuur (zomer, rennen), wind (herfst, springen, na de PoC), ijs (winter, stilstaan), water (lente, afstand: stappen en GPS-afstand, na de PoC) en de vijfde, natuur (lang buiten zijn). Elk jaargetijde temt het vorige; de vier moeten in balans komen. Uitgewerkt in [`design-docs/elementen.md`](design-docs/elementen.md).

## Vaste regels voor het verhaal

- Een hoofdstuk is **kort** en eindigt met precies **één quest** uit de catalogus.
- Naar Claude gaan alleen de **voornaam en leeftijd** van de speler en de questdoelen (zonder coördinaten of adres).
- Het verhaal past bij 8–12 jaar: spannend mag, eng of gewelddadig niet. Geen monsters die achter de speler aan zitten, geen gevaar voor de speler, niets dat in het donker gebeurt.
- Het verhaal werkt op **elk erf**: het gebruikt alleen de questdoelen van de speler.

## Nog te bepalen

Deze onderwerpen zijn nog niet uitgebrainstormd. Elk onderwerp krijgt een eigen map in `brainstorm/` en wordt daarna vastgelegd hier of in `design-docs/`.

- **Seizoen 2 en verder:** het doel en de opzet na "Het signaal".
- **Tempo:** hoe lang het duurt voordat de volgende wachter wakker wordt.

## Besluiten

| Datum | Onderwerp | Besluit | Besluitdocument | Vastgelegd in |
| :--- | :--- | :--- | :--- | :--- |
| 2026-10-25 | Verhaal (basis) | Speler is zichzelf met meegroeiende titel; communicator met inlogcode; jonge wachter uit een parallelle wereld op het erf; een kracht als tegenstander, nooit eng; drie soorten energie plus aanwijzingen; rust als ritme (virtuele batterij, wachttijd) | [`brainstorm/verhaal/besluit.md`](brainstorm/verhaal/besluit.md) | Game bible, [`design-docs/verhaal.md`](design-docs/verhaal.md) |
| 2026-10-25 | Verhaalstructuur | Seizoenen met een rode draad; seizoen 1 "Het signaal" in vier delen, ± 1 maand en ± 30 opdrachten, geteld in opdrachten en niet in dagen | [`brainstorm/verhaalstructuur/besluit.md`](brainstorm/verhaalstructuur/besluit.md) | Game bible, [`design-docs/verhaalstructuur.md`](design-docs/verhaalstructuur.md) |
| 2026-10-25 | Elementen | Vuur, ijs en natuur blijven; wind erbij (springen, na de PoC); elk element hoort bij een jaargetijde; kringloop volgt het jaar; samen verdrijven ze de kwade energie (voorlopig akkoord) | [`brainstorm/elementen/besluit.md`](brainstorm/elementen/besluit.md) | Game bible, [`design-docs/elementen.md`](design-docs/elementen.md) |
| 2026-10-25 | Het grote verhaal | Vier wachters (wind, ijs, water, vuur) en een vergeten vijfde, natuur, die Overzij in de Grauwte hulde; wachters wekken, balans brengen, kleur terug; einde: de natuurwachter vinden en helpen, nooit bevechten. Herziet het elementenbesluit (water = lente, natuur = vijfde) | [`brainstorm/grote-verhaal/besluit.md`](brainstorm/grote-verhaal/besluit.md) | Game bible, [`design-docs/verhaal.md`](design-docs/verhaal.md), [`design-docs/elementen.md`](design-docs/elementen.md) |
| 2026-10-25 | Namen | Overzij, de Grauwte; wachters Firo (vuur, maatje), Wian (wind), Ysa (ijs), Nera (water) en Elra (natuur, naam pas later ontdekt) | [`brainstorm/namen/besluit.md`](brainstorm/namen/besluit.md) | Game bible, [`design-docs/verhaal.md`](design-docs/verhaal.md), [`design-docs/elementen.md`](design-docs/elementen.md) |
| 2026-10-26 | Timing van de wachters | Wachters volgen de echte jaargetijden; de wachter van het start-jaargetijde is het maatje (voor het neefje: Wian); tempo open. Herziet "Firo is het maatje" | [`brainstorm/timing-wachters/besluit.md`](brainstorm/timing-wachters/besluit.md) | Game bible, [`design-docs/verhaal.md`](design-docs/verhaal.md) |
| 2026-10-26 | Werkwijze | Het verhaal is leidend; quests blijven meetbaar, en de techniek wordt zo nodig aangepast of uitgebreid | — | `CONTEXT.md`, game bible |
| 2026-10-26 | Opdrachten | Elke wachter een eigen familie opdrachten, plus variatie in vorm (combinatie, geheim, speurvraag); water = afstand (stappenteller, GPS-afstand), alleen afstand en nooit een route bewaren | [`brainstorm/opdrachten/besluit.md`](brainstorm/opdrachten/besluit.md) | Game bible, [`design-docs/quests.md`](design-docs/quests.md), [`design-docs/elementen.md`](design-docs/elementen.md) |
| 2026-10-26 | Falen | Het resultaat bepaalt het verhaal en het verhaal gaat altijd door; deels gehaald = half doorgekomen bericht, energie telt, vervolgopdracht (aanvullen, andere variant, kortere tijd), nooit dezelfde opdracht; na nog een mislukking een andere aanpak | [`brainstorm/falen/besluit.md`](brainstorm/falen/besluit.md) | Game bible, [`design-docs/quests.md`](design-docs/quests.md) |
| 2026-10-28 | Visuele stijl | Stijl B "Runen van Overzij": warme oude wereld van brons, leer en perkament, Grauwte = grijs; elementkleuren vast (wind lavendel, water waterblauw); vijf wachters als personageblad. Herziet de kleuren en letters uit sprint 1 | [`brainstorm/visuele-stijl/besluit.md`](brainstorm/visuele-stijl/besluit.md) | Game bible, [`design-docs/GQ-stijlgids.md`](design-docs/GQ-stijlgids.md) |
| 2026-10-26 | Beloning en voortgang | Naast titel en kleur: een logboek van Overzij en een communicator die stap voor stap functies vrijspeelt (bewegingen, ledkleur per wachter, microfoon en luidspreker, camera) | [`brainstorm/beloning/besluit.md`](brainstorm/beloning/besluit.md) | Game bible, [`design-docs/voortgang-en-beloning.md`](design-docs/voortgang-en-beloning.md) |
| 2026-10-26 | Ontwerp communicator | Staaf van 20 × 4 cm in expeditiestijl (veel 3D-print), lantaarnkop in de wachterkleur met lens voor de latere camera, draairing om af te stemmen op een wachter, één duimknop, vijf wachtersymbolen, holster aan de riem | [`brainstorm/communicator/besluit.md`](brainstorm/communicator/besluit.md) | Game bible, [`design-docs/communicator.md`](design-docs/communicator.md) |
| 2026-10-30 | Onboarding | De speler vindt de communicator (QR-code op de zijkant, code van 4 cijfers onder de schroefdop) en wordt de nieuwe wachter in opleiding; de vier wachters zijn zijn opleiders; computerstem en luidspreker vanaf het begin; eerste opdracht: communicatie-energie opladen door te rennen; kaart in kleur, de Grauwte zit in de beelden uit Overzij. Herziet het grote verhaal (grijze game-map) en de beloning (luidspreker) | [`brainstorm/onboarding/besluit.md`](brainstorm/onboarding/besluit.md) | Game bible, [`design-docs/verhaal.md`](design-docs/verhaal.md), [`design-docs/voortgang-en-beloning.md`](design-docs/voortgang-en-beloning.md) |
| 2026-11-12 | Stijl van de schermen | De schermen van de communicator (inloggen, controlepaneel, kaart) worden een realistisch metalen controlepaneel: ingebouwde schermen met amber en groene tekst, wijzerplaten met "DEFECT" tot reparatie, lampjes, alleen fysieke knoppen; inloggen = alleen numpad met groen display; kaart op een ouderwets beeldscherm. Herziet de stijlgids voor deze schermen | [`brainstorm/onboarding/besluit.md`](brainstorm/onboarding/besluit.md) | Game bible, [`design-docs/GQ-stijlgids.md`](design-docs/GQ-stijlgids.md) |
