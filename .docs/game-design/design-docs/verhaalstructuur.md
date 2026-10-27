---
bijgewerkt: 2026-10-25
besluiten:
  - .docs/game-design/brainstorm/verhaalstructuur/besluit.md
---

# Verhaalstructuur

## Samenvatting
Het verhaal loopt door in **seizoenen met een rode draad**. Elk seizoen duurt ongeveer een maand (± 30 opdrachten, één per hoofdstuk) en heeft een eigen doel en finale. Het grote mysterie, waar de kracht vandaan komt en wie erachter zit, loopt over alle seizoenen heen. Zie voor wereld en personages [`verhaal.md`](verhaal.md).

## Uitwerking

### Seizoenen
- Een seizoen telt in **opdrachten, niet in dagen**. Mist de speler een dag, dan duurt het seizoen iets langer.
- Elk seizoen eindigt met een **finale**, een **titel** voor de speler en een **open aanwijzing** over de kracht.

### Seizoen 1: Het signaal
| Deel | Opdrachten | Wat er gebeurt |
| :--- | :--- | :--- |
| 1. Het ding | ± 1–6 | De communicator komt binnen; er gebeurt niets tot de speler buiten beweegt. Eerste energiesoort ontdekt. |
| 2. Contact | ± 7–14 | Vage berichten van de wachter. Speurwerk op het erf onthult wie dat is en waar die zit. |
| 3. De opdracht | ± 15–25 | Tweede en derde energiesoort ontdekt; de speler snapt waarom de communicator bij hem is. Halverwege gaat de communicator kapot: eerste vaardigheidsuitdaging. |
| 4. Finale | ± 26–30 | Een groot bericht met alle drie de energiesoorten redt een eerste plek in de parallelle wereld. Eerste titel. Een aanwijzing over de kracht leidt naar seizoen 2. |

## Regels voor het verhaal en de AI
- Schrijf passend bij het **deel van het seizoen**: in deel 1 en 2 nog veel mysterie, pas in deel 3 wordt het doel duidelijk.
- Gebruik alleen energiesoorten die de speler al ontdekt heeft.
- Elk hoofdstuk eindigt met precies één opdracht.

## Voor de implementatie
- Per speler: seizoen, deel en aantal gehaalde opdrachten.
- Deze voortgang gaat mee naar Claude bij het schrijven van een hoofdstuk.

## Nog open
- Seizoen 2 en verder.
- Namen van wachter, wereld, kracht en energiesoorten.
