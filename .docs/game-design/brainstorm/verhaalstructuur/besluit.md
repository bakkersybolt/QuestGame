---
aangemaakt: 2026-10-25
status: besloten
onderwerp: verhaalstructuur en seizoen 1
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/verhaalstructuur.md
---

# Verhaalstructuur: besluit

## Vraag
Hoe is het doorlopende verhaal opgebouwd: één groot verhaal, losse delen of iets ertussenin? En hoe ziet het eerste deel eruit voor een speler van 8?

## Besluit
Het verhaal bestaat uit **seizoenen met een rode draad**. Elk seizoen heeft een eigen doel en een einde. Daaroverheen loopt het grote mysterie: waar komt de kracht vandaan, en wie zit erachter?

**Seizoen 1, "Het signaal"**, duurt ongeveer **een maand** met ongeveer **30 opdrachten** (ongeveer één per dag). Een seizoen telt in **opdrachten, niet in dagen**: mist de speler een dag, dan duurt het iets langer. Eén hoofdstuk heeft één opdracht.

## Kaders
- **Wel:** elk seizoen een afgerond doel en een finale; een open aanwijzing die naar het volgende seizoen leidt.
- **Niet:** een seizoen dat aan de kalender vastzit; een eindeloos verhaal zonder doel.

## Uitwerking voor gameplay en verhaal
Seizoen 1 in vier delen (aantallen zijn richtlijnen):

| Deel | Opdrachten | Wat er gebeurt |
| :--- | :--- | :--- |
| 1. Het ding | ± 1–6 | De communicator komt binnen. De speler logt in, en er gebeurt niets tot hij buiten gaat bewegen. Hij ontdekt de eerste energiesoort. |
| 2. Contact | ± 7–14 | Vage berichten van de wachter komen door. Met speurwerk op het erf ontdekt hij wie dat is en waar die zit. |
| 3. De opdracht | ± 15–25 | Hij ontdekt de tweede en derde energiesoort en snapt waarom de communicator bij hem is. Halverwege gaat de communicator kapot en moet hij hem repareren (eerste vaardigheidsuitdaging). |
| 4. Finale | ± 26–30 | Een groot bericht met alle drie de energiesoorten redt een eerste plek in de parallelle wereld (bijvoorbeeld de tegenhanger van de grote eik). De speler krijgt zijn eerste titel. Eén aanwijzing over de kracht blijft hangen: het begin van seizoen 2. |

## Overwogen en afgewezen
- **Eén groot verhaal met een einde:** daarna is het spel klaar.
- **Losse seizoenen zonder rode draad:** mist samenhang en het grote mysterie.
- **Kortere (± 8) of veel langere (20+) seizoenen:** te snel klaar of te lang voor een 8-jarige; gekozen is ± 30 opdrachten in een maand.

## Gevolgen voor het ontwerp
- De app houdt bij in welk seizoen en welk deel de speler zit, en hoeveel opdrachten hij heeft gehaald.
- Het ritme (virtuele batterij, wachttijd) moet passen bij ongeveer één opdracht per dag.

## Input voor Claude Code
- Per speler: huidig seizoen, deel van het seizoen en aantal gehaalde opdrachten.
- Bij het schrijven van een hoofdstuk krijgt Claude mee in welk deel van het seizoen de speler zit en welke energiesoorten al ontdekt zijn, zodat het verhaal past bij de opbouw.
- Een seizoen eindigt met een finale-hoofdstuk en een titel; daarna start het volgende seizoen.

## Open vragen
- Het doel en de opzet van seizoen 2 en verder.
- Hoe het verhaal zich aanpast als de PoC nog geen verhaalgeheugen heeft.
- Namen van de wachter, de wereld, de kracht en de energiesoorten.
