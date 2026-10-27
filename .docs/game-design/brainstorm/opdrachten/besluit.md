---
aangemaakt: 2026-10-26
status: besloten
onderwerp: gevarieerde opdrachten (opdrachtfamilies per wachter)
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/quests.md
  - .docs/game-design/design-docs/elementen.md
---

# Opdrachten: besluit

## Vraag
Als de opdrachten steeds "een stukje rennen" en "buiten zijn" zijn, raakt de speler snel de interesse kwijt. Hoe blijven de opdrachten een jaar lang gevarieerd en uitdagend?

## Besluit
**Elke wachter brengt een eigen familie opdrachten mee.** Een nieuwe wachter die wakker wordt, betekent echt nieuwe soorten opdrachten. Daarbovenop is er variatie in de **vorm** van een opdracht.

**Water is afstand:** water stroomt en legt een weg af. Het wordt gemeten met een **stappenteller** en **GPS-afstand**. (Dit vervangt "rustig wandelen".)

**Privacyregel:** de controller berekent alleen de **afstand**; er wordt **geen looproute of GPS-positie** bewaard of verstuurd.

## Kaders
- **Wel:** elke opdracht blijft meetbaar; nieuwe sensoren mogen als dat het verhaal beter maakt.
- **Niet:** een looproute van het kind op de server.

## Uitwerking voor gameplay en verhaal

| Familie | Opdrachten | Meting |
| :--- | :--- | :--- |
| Vuur (snelheid) | Sprinten, rennen naar een questdoel, heen en weer pendelen | Beweging, GPS-afstand |
| Wind (lucht) | Springen, rondjes draaien, de communicator hoog in de lucht houden | Beweging |
| IJs (stilte) | Stilstaan, sluipen (heel langzaam bewegen), op één been balanceren, doodstil zijn | Beweging, microfoon |
| Water (afstand) | "De rivier laten stromen" (een aantal stappen, groeit per opdracht), "van bron naar zee" (van doel A naar B en terug, steeds verder), "de bedding volgen" (langs drie doelen in vaste volgorde); bonus bij regen | Stappenteller, GPS-afstand, weer |
| Natuur (Elra) | Lang buiten zijn, een zonnige plek zoeken, een schaduwplek onder een boom zoeken | Buiten-score, licht, temperatuur |

**Variatie in vorm:**
- **Combinaties:** "eerst sluipen, dan sprinten".
- **Geheime opdrachten:** de speler hoort pas na afloop wat er gemeten werd.
- **Speurvragen:** iets op het erf bekijken en binnen het antwoord invullen.

## Overwogen en afgewezen
- **Water als rustig wandelen:** niet sterk genoeg; afstand past beter bij stromen.

## Gevolgen voor het ontwerp
- **Vraagt nieuwe meetmogelijkheden:** stappenteller, GPS-afstand, microfoon (stilte), lichtsensor (zon/schaduw), springen en draaien herkennen. Zie `.docs/open-vragen/sensoren-communicator.md`.
- De questcatalogus (`ontwerp/04-datamodel.md`) groeit met deze quest-types en met combinaties.
- De privacyregel over GPS (`ontwerp/08-randvoorwaarden-en-scope.md`) wordt: alleen afstand, nooit posities of route.

## Input voor Claude Code
- Elk quest-type hoort bij een familie (element).
- Claude kiest alleen opdrachten uit families van wachters die wakker zijn (natuur altijd).
- Een opdracht kan een combinatie van quest-types zijn, of "geheim" (de meting wordt pas na afloop getoond).
- Waterafstand wordt op de controller berekend; alleen het getal gaat naar de backend.

## Open vragen
- Welke sensoren de communicator krijgt (zie open vraag).
- Hoe moeilijkheid oploopt binnen een familie.
