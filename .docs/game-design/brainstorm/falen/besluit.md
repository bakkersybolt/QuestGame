---
aangemaakt: 2026-10-26
status: besloten
onderwerp: falen en opnieuw proberen
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/quests.md
---

# Falen en opnieuw proberen: besluit

## Vraag
Hoe voelt een opdracht die niet (helemaal) gehaald is in het verhaal? De speler mag niet vastlopen of steeds hetzelfde moeten doen, want dan is de interesse snel weg.

## Besluit
**Het resultaat bepaalt het verhaal, en het verhaal gaat altijd door.** Een niet-volledig gehaalde opdracht betekent: **het bericht is half doorgekomen.** De energie die de speler wel opwekte komt aan; er gaat niets verloren. Het volgende hoofdstuk sluit aan op wat er gebeurde, met een **vervolgopdracht** in plaats van dezelfde opdracht opnieuw, bijvoorbeeld:

- het bericht kwam niet goed of niet duidelijk door: **nog een beetje energie aanvullen**;
- een **andere variant** van dezelfde familie;
- de tijd is **korter**, waardoor het juist moeilijker wordt;
- enzovoort, passend bij het verhaal.

Faalt het opnieuw, dan bedenkt het maatje een **andere aanpak** (bijvoorbeeld een makkelijkere variant). De speler loopt nooit vast.

## Kaders
- **Wel:** gedeeltelijke energie telt; aanmoedigend; het maatje helpt.
- **Niet:** dezelfde opdracht herhalen; straf (de Grauwte groeit niet door falen); een verhaal dat stilstaat.

## Uitwerking voor gameplay en verhaal
- Voorbeeld: de speler moest 3 keer 20 seconden rennen en deed er 2. Wian: "Ik ving iets op, maar het einde van je bericht viel weg. Kun je nog één korte sprint geven?"
- Voorbeeld: stilstaan lukte maar 40 van de 60 seconden. Ysa: "Het signaal was er bijna. Probeer het eens sluipend, dan blijft het rustiger."

## Overwogen en afgewezen
- **De Grauwte groeit bij falen:** voelt als straf en ontmoedigt.
- **Neutraal opnieuw proberen (zelfde opdracht):** leeg, en de speler raakt de interesse kwijt.

## Gevolgen voor het ontwerp
- Raakt stroom C in `ontwerp/02-gebruikers-en-stromen.md` ("Quest niet gehaald: de speler kan de quest opnieuw proberen"): wordt een vervolghoofdstuk met een aansluitende opdracht.
- Vraagt dat Claude het resultaat (gehaald, deels, wat ontbrak) meekrijgt bij het volgende hoofdstuk; dat lijkt op het verhaalgeheugen dat nu na de PoC staat.

## Input voor Claude Code
- Het resultaat van een opdracht is gehaald, deels gehaald of niet gehaald, met wat er ontbrak.
- Bij deels of niet gehaald schrijft Claude een vervolghoofdstuk met een aansluitende opdracht (aanvullen, andere variant, kortere tijd), nooit dezelfde opdracht opnieuw.
- Gedeeltelijk opgewekte energie telt mee.
- Na een tweede mislukking kiest Claude een makkelijkere of andere aanpak.

## Open vragen
- Moet het resultaat-in-het-verhaal al in de PoC, of pas met het verhaalgeheugen?
