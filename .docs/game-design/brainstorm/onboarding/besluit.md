---
aangemaakt: 2026-10-30
bijgewerkt: 2026-11-12
status: besloten
onderwerp: het inleidingsverhaal (onboarding) tot en met de eerste opdracht
herziet:
  - .docs/game-design/brainstorm/beloning/besluit.md (luidspreker werkt vanaf het begin)
  - .docs/game-design/design-docs/verhaal.md (rol van de wachters en van de speler)
  - .docs/game-design/brainstorm/grote-verhaal/besluit.md (de kaart is in kleur; de Grauwte zit in de beelden uit Overzij)
  - .docs/game-design/design-docs/GQ-stijlgids.md (schermen van de communicator: realistisch metalen controlepaneel)
schetsen:
  - https://claude.ai/artifact/AcxifNp9pjSyaUuSBrvXPw
  - .docs/game-design/brainstorm/onboarding/schermen/ (1b, 3b en 4b als losse pagina's)
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/verhaal.md
  - .docs/game-design/design-docs/voortgang-en-beloning.md
  - .docs/game-design/design-docs/GQ-stijlgids.md
---

# Het inleidingsverhaal: besluit

## Vraag
Hoe begint QuestGame? Van het vinden van de communicator tot en met de eerste opdracht: wat ziet, hoort en doet het kind, en hoe reageert de communicator?

## Besluit

### Wie is de speler?
De communicator was bedoeld voor een **nieuwe, jonge wachter in opleiding** in Overzij. Tijdens het versturen sloeg de **Grauwte** toe, en de communicator belandde in onze wereld, bij de speler. Zo wordt de speler zelf **de nieuwe wachter**.

De vier wachters (Wian, Ysa, Nera, Firo) zijn zijn **opleiders**. Ze blijven jong: ze zijn een stap verder dan de speler, als oudere leerlingen of grote broers en zussen, geen volwassen leraren. Zo blijven de personagebladen kloppen.

### De opening, stap voor stap

| # | Moment | Wat er gebeurt |
| :--- | :--- | :--- |
| 1 | **De vondst** | Het kind vindt de communicator. Op de zijkant staat een **QR-code**. |
| 2 | **De schroefdop** | Onder de schroefdop zitten de aan/uit-knop en een **code van 4 cijfers**. |
| 3 | **Aanzetten** | De kop **knippert rood** en een **computerstem** zegt: "Niet verbonden. Log in." |
| 4 | **Scannen** | Het kind scant de QR-code en komt op de **inlogpagina**. |
| 5 | **Inloggen** | Het kind tikt de code van 4 cijfers in. |
| 6 | **Het controlescherm** | Het kind komt op het **controlescherm van de communicator**: het scherm waarmee de wachters met elkaar praten. Er is een **videoscherm** voor videoberichten, een **berichtenscherm** en een knop naar de **kaart**. De vier wachters staan erop als **avatars**, maar zijn **offline** (grijs). |
| 7 | **Energie laag** | Een **meter voor communicatie-energie** staat bijna op nul. Daardoor is er geen verbinding met het netwerk en werken nog niet alle functies (de communicator is kapot). |
| 8 | **De eerste opdracht** | Er verschijnt een melding: **"Communicatie-energie laag! Laad op door buiten te rennen."** Dit is de eerste opdracht (`run_intervals`). |
| 9 | **Na het eerste rondje** | De meter loopt een stuk op. Het **maatje** (in de herfst Wian) knippert een paar keer kort **online**. Er komt een **half tekstbericht** binnen: de Grauwte heeft toegeslagen en de communicatie werkt niet goed. Het **videoscherm ruist** even en gaat weer uit. Half leesbaar staat er dat er snel een nieuw bericht komt, en dat de nieuwe wachter de meter **helemaal moet opladen**. |

Stap 1 tot en met 9 is het eerste deel om in de PoC te testen.

### De computerstem
- De communicator heeft een **eigen computerstem**. Die is geen wachter.
- De **luidspreker werkt vanaf het begin**. De microfoon blijft iets wat de speler later vrijspeelt.

### Het controlescherm
- Links de vier wachters als avatars. Bij de start staan ze er **zonder naam**, alleen met hun element en "offline". Een wachter krijgt zijn naam pas als hij zich meldt (Wian na het eerste rondje).
- In het midden het **videoscherm** en de **berichten**.
- Daaronder een rij **meters en lampjes** die bij de communicator horen: **temperatuur**, **kompas** en **batterij**, en lampjes voor onder meer verbinding, beweging, plaats, licht, microfoon en camera. Een deel werkt nog niet omdat de communicator **gerepareerd** moet worden (een moersleuteltje bij de meter). Welke meters bij de start werken, werken we later uit.
- Rechts de meter voor **communicatie-energie** en de knop naar de **kaart**.

### De kaart en de Grauwte
- De kaart van het erf is **gewoon helemaal in kleur**: dat is onze wereld.
- De Grauwte blijkt alleen uit wat er **vanuit Overzij** binnenkomt: de **beelden en foto's** die de wachters meesturen zijn grijs en grauw. Ze worden **mooier en kleuriger** naarmate de speler opdrachten haalt.
- Zo kan de speler meteen vergelijken: hier kleur, daar grijs, op precies dezelfde plek.

### Stijl van de schermen: realistisch controlepaneel (2026-11-12, definitief)
Het spel wordt **realistischer**. De schermen van de communicator zien eruit als een **controlepaneel van licht, versleten metaal**, als een echt apparaat.

- **Paneel:** losse metalen platen met schroeven, krassen en wat vuil; namen en labels als ingestempelde etiketten.
- **Schermen:** ingebouwd in een donkere rand, met scanlijnen. Tekst op een scherm staat in een terminalletter: **amber** voor berichten, **groen** voor displays.
- **Bediening:** alleen **fysieke knoppen** (drukknoppen, koepelknoppen, toetsen), geen uitschuifpanelen of zwevende vensters.
- **Meters en lampjes:** echte **wijzerplaten** en **ingebouwde lampjes** met een metalen ring. Een meter die nog gerepareerd moet worden krijgt een rood **DEFECT**-labeltje; dat geldt ook op de kaart.
- **De wachters** staan als portret in ronde **patrijspoortjes**, in hun eigen stijl uit de personagebladen.

De drie gekozen schermen (schetsen op het ontwerpbord):

| Scherm | Schets | Wat erop staat |
| :--- | :--- | :--- |
| Inloggen | 1b | Alleen een **numpad** op een metalen plaat, met de cijfers in een **groen display**. Geen afbeelding van de communicator en geen andere tekst. Wissen = rode toets met pijl, verbinden = groene toets met vinkje. |
| Controlepaneel | 3b | Bovenin rode koepelknoppen, de naam "Wachtersnet" en een display met de verbinding. Links de wachters in patrijspoortjes, midden het videoscherm en de berichtenterminal, rechts de meter voor communicatie-energie. Onderin kompas, temperatuur en batterij, zes lampjes en de knoppen "Kaart" en de grote rode hoofdknop. |
| Kaart | 4b | De kaart (in kleur) op een **ouderwets beeldscherm**: beige kast, bol glas, scanlijnen en flikkering. Rechts kompas en temperatuur, een knop per plek met een lampje (de gekozen plek licht op het scherm op), in- en uitzoomen en een knop "Overzij" voor het grijze beeld van die plek. |

Dit **herziet de stijlgids** "Runen van Overzij" voor de schermen van de communicator. De wachters, Overzij en de personagebladen blijven in die stijl.

### Communicatie-energie### Communicatie-energie
- Eén meter voor **communicatie-energie**, los van de energie per element (aanname, nog te bevestigen).
- Lage energie verklaart waarom de wachters offline zijn en waarom video en berichten haperen.

## Kaders
- **Wel:** mysterie, haperende verbinding, het gevoel dat je iets gevonden hebt wat niet voor jou bedoeld was en dat je er toch bij hoort.
- **Niet:** eng. Rood knipperen en ruis zijn spannend en geheimzinnig, geen alarm of gevaar.
- Het maatje blijft de wachter van het jaargetijde waarin de speler begint.

## Uitwerking voor gameplay en verhaal
- Het kind hoeft niets uitgelegd te krijgen: de communicator zegt zelf wat er moet gebeuren ("log in"), en het scherm zegt zelf wat de volgende stap is ("laad op door te rennen").
- De eerste opdracht komt niet van een wachter maar van de communicator zelf. Pas na het eerste rondje is er een eerste, half contact.
- Dit past bij deel 1 van seizoen 1, "Het ding": er gebeurt niets tot de speler buiten beweegt.

## Overwogen en afgewezen
- **Een pakketje met de post:** het wordt een vondst.
- **De communicator bedoeld voor Elra of voor een van de vier wachters:** het wordt een nieuwe wachter in opleiding, dus de speler zelf.
- **Alleen rood knipperen, zonder stem:** het wordt een computerstem.
- **Een grijze kaart die inkleurt:** de kaart blijft in kleur, zodat de speler kan vergelijken met de grijze beelden uit Overzij.
- **Volwassen meesters:** de wachters blijven jong en zijn oudere leerlingen.

## Gevolgen voor het ontwerp
- **Herziet het beloningsbesluit:** de luidspreker is geen functie meer die je vrijspeelt.
- **Herziet `design-docs/verhaal.md`:** de wachters zijn de opleiders van de speler; de speler is de nieuwe wachter.
- **Herziet het grote-verhaalbesluit:** de game-map begint niet grijs. De kaart is in kleur; de beelden uit Overzij zijn grijs en kleuren in.
- **Herziet de stijlgids:** de schermen van de communicator worden een realistisch metalen controlepaneel (zie `design-docs/GQ-stijlgids.md`, versie 1.1).
- **Schermen:** een inlogscherm met een code van 4 cijfers, een controlescherm (video, berichten, kaart, wachters, energiemeter) en een kaartscherm.

## Input voor Claude Code
- Inloggen gaat met een **code van 4 cijfers** die bij de communicator hoort. De QR-code verwijst naar de inlogpagina.
- De firmware laat bij het aanzetten zonder koppeling de kop rood knipperen en speelt een vaste zin af ("Niet verbonden. Log in.").
- Per speler: een **communicatie-energie** (0–100) die oploopt met gehaalde opdrachten.
- De eerste opdracht (`run_intervals`) is een vaste opdracht van de communicator, geen hoofdstuk van Claude.
- Het eerste bericht van het maatje is een vast, half leesbaar bericht.
- Het controlescherm toont meters en lampjes van de communicator (temperatuur, kompas, batterij; verbinding, beweging, plaats, licht, microfoon, camera), elk met een toestand: werkt, werkt niet, moet gerepareerd worden.
- De kaart van het erf is in kleur. Beelden uit Overzij hebben een kleurniveau dat oploopt met de voortgang.

## Open vragen
- Geldt de metalen stijl ook voor schermen buiten de communicator, zoals het logboek en de beelden uit Overzij?
- Welke meters en lampjes werken bij de start, en welke reparatie maakt welke meter weer actief?
- Wat de kop van de communicator doet na het inloggen (voorstel: rustig grijs met een zwak gouden randje).
- Is communicatie-energie echt één meter, los van de energie per element?
- Hoeveel rondjes zijn nodig om de meter helemaal vol te krijgen, en wat gebeurt er dan?
- Waar en hoe vindt het kind de communicator (wie legt hem neer)?
- Vier cijfers zijn makkelijk te raden. Is dat genoeg, of hoort er later een tweede stap bij (bijvoorbeeld via de ouder)?
