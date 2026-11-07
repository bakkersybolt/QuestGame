---
bijgewerkt: 2026-11-07
besluiten:
  - .docs/game-design/brainstorm/verhaal/besluit.md
  - .docs/game-design/brainstorm/elementen/besluit.md
  - .docs/game-design/brainstorm/grote-verhaal/besluit.md
  - .docs/game-design/brainstorm/namen/besluit.md
  - .docs/game-design/brainstorm/timing-wachters/besluit.md
  - .docs/game-design/brainstorm/onboarding/besluit.md
---

# Verhaal

## Samenvatting
De speler vindt een mysterieuze **communicator** (de controller), bedoeld voor een nieuwe wachter in opleiding. Zo wordt hij zelf **de nieuwe wachter**. Via dat apparaat komt een **wachter** uit de parallelle wereld **Overzij** in contact met hem. Overzij ligt op precies dezelfde plek als het eigen erf en is gehuld in de **Grauwte**: alles is grijs en de vier wachters slapen. De oorzaak is de vijfde wachter, **natuur**, die door de anderen vergeten is. In onze wereld zijn antwoorden te vinden die kunnen helpen. De speler wekt buiten **energie** op door te bewegen, zoekt **antwoorden** op het erf en stuurt die binnen door. Wat er precies aan de hand is, ontdekt hij stap voor stap.

## Uitwerking

### De held
- De speler is **zichzelf**, met zijn eigen voornaam.
- Hij krijgt in het verhaal een **titel of rang die meegroeit** met wat hij bereikt.

### De verhaalboog
1. **Vinden:** de speler vindt de communicator. Een QR-code op de zijkant leidt naar de inlogpagina; onder de schroefdop staat een code van 4 cijfers. Aangezet knippert de kop rood en zegt een computerstem: "Niet verbonden. Log in." De volledige opening staat in [`../brainstorm/onboarding/besluit.md`](../brainstorm/onboarding/besluit.md).
2. **Speurwerk:** de speler ontdekt hoe de communicator werkt, wie er aan de andere kant zit en waarom het ding bij hem is.
3. **Het doel bereiken:** hij helpt de parallelle wereld. Het verhaal en de opdrachten worden steeds duidelijker en specifieker.

### De wereld
- Een **parallelle wereld** op dezelfde plek als het erf. Alleen via de communicator is contact mogelijk.
- De **kaart van het erf is in kleur** (onze wereld). De Grauwte zie je in de **beelden en foto's uit Overzij**: die zijn grijs en worden mooier en kleuriger naarmate de speler opdrachten haalt.
- Plekken op het erf hebben een tegenhanger aan de andere kant: de grote eik, de schuur, het bankje.
- Werkt op **elk erf**, met de eigen questdoelen van de speler.

### De communicator
- Naar onze wereld gestuurd omdat hier **antwoorden** te vinden zijn die de parallelle wereld kunnen helpen.
- Heeft **energie** nodig om te communiceren. Die energie wekt de speler buiten op door te bewegen.
- Heeft een **virtuele batterij** die moet opladen (zie Ritme).

### Resources
| Resource | Hoe verdien je het | Waarvoor |
| :--- | :--- | :--- |
| Energie: vuur | Rennen (`run_intervals`) | Berichten versturen |
| Energie: ijs | Stilstaan (`stand_still`) | Berichten versturen |
| Energie: natuur | Lang buiten zijn (`be_outside`) | Voedt (ongemerkt) de vergeten natuurwachter |
| Energie: wind (na de PoC) | Springen | Berichten versturen |
| Energie: water (na de PoC) | Afstand (stappen, GPS-afstand) | Berichten versturen |
| Aanwijzingen en antwoorden | Speurwerk op het erf | Het verhaal ontsluiten, de wereld helpen |
| Communicatie-energie | Gehaalde opdrachten (de eerste: rennen) | Verbinding met het wachtersnet; bij lage energie zijn de wachters offline en haperen video en berichten |

- De energiesoorten worden **een voor een ontdekt**. Een bericht kan om een mix vragen.
- De energiesoorten zijn de elementen; zie [`elementen.md`](elementen.md).
- De titel of rang is voortgang, geen resource.

### Ritme en rust
- Rust is geen resource, maar zit in het spel ingebouwd: de communicator moet **opladen** (virtuele batterij) en de speler **wacht op een reactie** uit de parallelle wereld.
- De ouder stelt de speeltijd in: kort op schooldagen, meer in het weekend.

### Vaardigheidsuitdagingen
- **Af en toe, als verhaalmoment**, niet elk hoofdstuk.
- Voorbeelden: snel een bericht typen omdat er weinig energie is (meer energie = meer tijd); de software repareren met een volgorde-puzzel (pijltjes of blokjes).
- Moeilijker naarmate de speler ouder of verder is. Hooguit een paar minuten.

### Personages
| Personage | Wie | Rol |
| :--- | :--- | :--- |
| Firo | Vuurwachter (zomer), jongen | Maatje als de speler in de zomer begint |
| Wian | Windwachter (herfst), jongen | Maatje als de speler in de herfst begint (de eerste speler) |
| Ysa | IJswachter (winter), meisje | Maatje als de speler in de winter begint |
| Nera | Waterwachter (lente), meisje | Maatje als de speler in de lente begint |

De vier wachters zijn jong, maar een stap verder dan de speler: ze zijn zijn **opleiders**, als oudere leerlingen of grote broers en zussen. De speler is de **nieuwe wachter in opleiding**. Ze worden een voor een wakker in de volgorde van de echte jaargetijden, te beginnen met de wachter van het jaargetijde waarin de speler start. Die is het maatje. Samen moeten ze in balans komen.
| Elra | De natuurwachter: de vijfde en sterkste wachter, naam vergeten (de speler ontdekt die), vergeten en buitengesloten door de andere vier | Oorzaak van de Grauwte; niet slecht maar eenzaam; aan het eind gevonden en geholpen |
| De Grauwte | Grijze waas over Overzij, veroorzaakt door de natuurwachter | Zichtbare dreiging; verdwijnt als de natuurwachter zijn plek terugkrijgt |

Uitgewerkt in [`../brainstorm/grote-verhaal/besluit.md`](../brainstorm/grote-verhaal/besluit.md).

## Regels voor het verhaal en de AI
- **Nooit bevechten:** de natuurwachter wordt gezocht, gevonden en geholpen, niet verslagen. Onthul pas laat dat hij de oorzaak is en dat buiten zijn hem voedt.
- **Kleur:** wat de speler bevrijdt, krijgt kleur terug; Overzij begint grijs. De kaart van het erf blijft in kleur; het grijs zit in de beelden uit Overzij.
- **Nooit eng:** geen monsters die achter de speler aan zitten, geen gevaar voor de speler, niets dat in het donker gebeurt. De wachter raakt hooguit verzwakt of valt in slaap.
- Onthul het mysterie **stap voor stap**; geef niet alles in de eerste hoofdstukken weg.
- De wachter spreekt de speler aan met zijn voornaam en zijn titel.
- Plekken op het erf alleen via de questdoelen (soort, naam, afstand, richting). Geen buren, adres of coördinaten.
- Een antwoordvraag gaat altijd over iets wat de app kan controleren met de questdoelen.

## Voor de implementatie
- Inloggen met een code van 4 cijfers onder de schroefdop; de QR-code op de zijkant leidt naar de inlogpagina.
- Per speler: communicatie-energie (0–100).
- Per speler: energie per soort, verzamelde aanwijzingen, titel of rang, welke energiesoorten ontdekt zijn.
- Beheer: speeltijd per dagtype (duur virtuele batterij, wachttijd op een reactie).
- Antwoordvragen die de app controleert tegen de questdoelen.
- Korte vaardigheidsuitdagingen (typen, volgorde-puzzel) met een tijd die afhangt van de energie.
- Na de PoC: foto's van de andere kant (camera en beeld-AI).

## Nog open
- Structuur: zie [`verhaalstructuur.md`](verhaalstructuur.md).
- Het tempo: hoe lang het duurt voordat de volgende wachter wakker wordt.
- Zie ook `.docs/open-vragen/elementen-herzien.md`, `foto-van-de-andere-kant.md` en `lampje-op-communicator.md`.
