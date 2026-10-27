---
aangemaakt: 2026-10-26
status: besloten
onderwerp: beloning en voortgang
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/voortgang-en-beloning.md
---

# Beloning en voortgang: besluit

## Vraag
Wat krijgt de speler behalve het volgende hoofdstuk, de titel of rang en de kleur die terugkomt op de kaart?

## Besluit
Twee beloningen, naast titel en kleur:

1. **Het logboek van Overzij.** Elke aanwijzing, elk bericht en elke ontwaakte wachter krijgt een pagina. Langzaam ontstaat het verhaal van Overzij en van Elra. De speler kan het teruglezen.
2. **De communicator groeit.** Functies van het apparaat worden **stap voor stap vrijgespeeld**. Zo leert de speler de werking langzaam kennen en wordt hij niet overrompeld.

| Functie | Wat de speler vrijspeelt |
| :--- | :--- |
| Bewegingssensor | Nieuwe bewegingen, zoals rondjes draaien met de arm of springen |
| Ledverlichting | Elke wachter heeft een kleur; als een wachter vrij is gespeeld, verandert de kleur op de communicator |
| Microfoon en luidspreker | Op een gegeven moment korte berichten inspreken via de communicator en een reactie horen |
| Camera | Beelden scannen (bijvoorbeeld "kijken naar de andere kant") |

## Kaders
- **Wel:** één nieuwe functie tegelijk, met uitleg in het verhaal.
- **Niet:** alle functies in één keer.

## Uitwerking voor gameplay en verhaal
- Een nieuwe functie is een moment in het verhaal: de wachter legt uit wat er wakker is geworden in de communicator.
- Het lampje kleurt mee met de wachters: eerst de kleur van het maatje, later meer kleuren.
- Het logboek vult zich met wat de speler ontdekt; de pagina over Elra blijft tot de onthulling leeg of onleesbaar.

## Overwogen en afgewezen
- **Iets echts in de hand** (een geprint zegel of kaart van de ouder): leuk, maar kost de ouder moeite. Kan later nog als extra.

## Gevolgen voor het ontwerp
- **Vraagt nieuwe meetmogelijkheden en onderdelen:** ledverlichting (RGB), microfoon, luidspreker, camera. Zie `.docs/open-vragen/sensoren-communicator.md` en `lampje-op-communicator.md`.
- De firmware moet functies per speler kunnen aan- en uitzetten.
- **Privacy (nieuw):** de stem van het kind (microfoon) en camerabeelden zijn gevoelig. Er is een regel nodig voor wat er wordt opgenomen, waar het heen gaat en hoe lang het bewaard blijft. Zie `.docs/open-vragen/stem-en-camera-privacy.md`.
- Een reactie horen via de luidspreker vraagt voorlezen (text-to-speech), nu buiten de PoC.

## Input voor Claude Code
- Per speler: vrijgespeelde functies van de communicator en de logboekpagina's.
- Claude krijgt mee welke functies vrij zijn en gebruikt alleen die in opdrachten.
- Het logboek is een scherm in de app dat meegroeit met het verhaal.

## Open vragen
- In welke volgorde de functies vrijkomen.
- Privacy van stem en camera.
