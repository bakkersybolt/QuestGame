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
5. **Resultaat:** gehaald → het volgende hoofdstuk kan. Niet gehaald → de speler ziet wat ontbrak en kan het opnieuw proberen.

Na de PoC: het spel gaat na elk hoofdstuk **op slot** tot de quest buiten is gedaan, en Claude verwerkt wat de speler buiten deed in het vervolg (**verhaalgeheugen**).

## Wat een quest kan zijn

Een quest moet altijd **meetbaar** zijn door de controller. Claude kiest alleen uit de vaste catalogus.

| Quest-type | Wat de speler doet | Grenzen | Element |
| :--- | :--- | :--- | :--- |
| `run_intervals` | Een paar keer kort rennen | 1–5 keer, 10–60 s | Vuur (vuurrood) |
| `stand_still` | Stilstaan, eventueel bij een plek | 10–120 s | IJs (ijsblauw) |
| `be_outside` | Een tijd buiten zijn | 5–60 min | Natuur (jadegroen) |

Later mogelijk (na de PoC): rennen van A naar B (GPS), stilstaan op een bepaalde plek, springen, fotoquests (camera).

## De speelwereld is het echte erf

- Het speelveld is de eigen tuin en directe omgeving, binnen een getekende grens.
- Quests gebruiken echte **questdoelen**: "de grote eik, 26 m noord", "het bankje", "de schuur". Claude krijgt alleen soort, naam, afstand en richting vanaf de basis.
- **Huizen van buren** krijgen nooit een rol of label in het verhaal.

## Toon en uitstraling

- **Episch avontuur**, geïnspireerd door de sfeer van LEGO Ninjago (dramatisch, elementen, goud) en Pokémon GO (helder, uitnodigend). **Inspiratie, geen kopie**: geen namen, figuren of logo's daaruit.
- Elementen bestaan al in de vormgeving: **vuur, ijs en natuur**, elk gekoppeld aan een quest-type. Goud staat voor beloning en "quest gehaald".

## Vaste regels voor het verhaal

- Een hoofdstuk is **kort** en eindigt met precies **één quest** uit de catalogus.
- Naar Claude gaan alleen de **voornaam en leeftijd** van de speler en de questdoelen (zonder coördinaten of adres).
- Het verhaal past bij 8–12 jaar: spannend mag, eng of gewelddadig niet.

## Nog te bepalen

Deze onderwerpen zijn nog niet uitgebrainstormd. Elk onderwerp krijgt een eigen map in `brainstorm/` en wordt daarna vastgelegd hier of in `design-docs/`.

- **Wereld:** waar speelt het verhaal zich af, en hoe wordt het echte erf onderdeel van die wereld?
- **Hoofdpersoon:** is de speler zelf de held, of speelt hij een personage?
- **Personages:** een gids of mentor, een tegenstander, bijfiguren.
- **De controller in het verhaal:** wat is het apparaat binnen de verhaalwereld?
- **De elementen:** betekenen vuur, ijs en natuur ook iets in het verhaal?
- **Structuur:** losse hoofdstukken, verhaalbogen, seizoenen? Hoe lang duurt een avontuur?
- **Falen en opnieuw proberen:** hoe voelt een niet-gehaalde quest in het verhaal?
- **Beloning en voortgang:** wat krijgt de speler behalve het volgende hoofdstuk?

## Besluiten

| Datum | Onderwerp | Besluit | Besluitdocument | Vastgelegd in |
| :--- | :--- | :--- | :--- | :--- |
| _nog geen_ | | | | |
