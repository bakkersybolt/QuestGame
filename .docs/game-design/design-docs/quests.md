---
bijgewerkt: 2026-10-26
besluiten:
  - .docs/game-design/brainstorm/opdrachten/besluit.md
  - .docs/game-design/brainstorm/falen/besluit.md
---

# Quests (opdrachten)

## Samenvatting
Elke wachter brengt een eigen **familie opdrachten** mee. Zo voelt elke nieuwe wachter als iets nieuws. Daarbovenop varieert de **vorm**: combinaties, geheime opdrachten en speurvragen. Elke opdracht blijft meetbaar. Zie voor de elementen [`elementen.md`](elementen.md).

## Uitwerking

| Familie | Opdrachten | Meting | In de PoC |
| :--- | :--- | :--- | :--- |
| Vuur (snelheid) | Sprinten (`run_intervals`), rennen naar een questdoel, heen en weer pendelen | Beweging, GPS-afstand | Sprinten |
| Wind (lucht) | Springen, rondjes draaien, de communicator hoog houden | Beweging | — |
| IJs (stilte) | Stilstaan (`stand_still`), sluipen, op één been balanceren, doodstil zijn | Beweging, microfoon | Stilstaan |
| Water (afstand) | De rivier laten stromen (stappen), van bron naar zee (A naar B, steeds verder), de bedding volgen (langs drie doelen); bonus bij regen | Stappenteller, GPS-afstand, weer | — |
| Natuur (Elra) | Lang buiten zijn (`be_outside`), een zonnige plek zoeken, een schaduwplek zoeken | Buiten-score, licht, temperatuur | Buiten zijn |

**Vormen:**
- **Enkel:** één opdracht uit één familie.
- **Combinatie:** twee of meer opdrachten na elkaar, eventueel uit verschillende families.
- **Geheim:** de speler weet vooraf niet precies wat er gemeten wordt; na afloop hoort hij het.
- **Speurvraag:** buiten iets bekijken, binnen het antwoord invullen (gecontroleerd met de questdoelen).

### Falen
- Het resultaat bepaalt het verhaal; het verhaal gaat altijd door.
- Deels gehaald: het bericht is half doorgekomen, de energie telt. Het volgende hoofdstuk geeft een vervolgopdracht: energie aanvullen, een andere variant of minder tijd.
- Nooit dezelfde opdracht opnieuw. Na nog een mislukking bedenkt het maatje een andere, eventueel makkelijkere aanpak.

## Regels voor het verhaal en de AI
- Behandel falen als "half doorgekomen", nooit als straf.
- Kies alleen uit families van wachters die wakker zijn; natuur kan altijd (de speler weet nog niet waarom).
- Wissel families en vormen af; niet twee keer achter elkaar dezelfde opdracht.
- Laat de moeilijkheid langzaam oplopen.
- Leg in het verhaal uit waarom juist deze opdracht nodig is.

## Voor de implementatie
- Questcatalogus uitbreiden met de quest-types hierboven, met familie, meting en grenzen.
- Combinatie- en geheime opdrachten ondersteunen.
- GPS: alleen afstand berekenen op de controller; geen posities of route bewaren of versturen.

## Nog open
- Welke sensoren de communicator krijgt: `.docs/open-vragen/sensoren-communicator.md`.
- Grenzen en moeilijkheidsopbouw per quest-type.
