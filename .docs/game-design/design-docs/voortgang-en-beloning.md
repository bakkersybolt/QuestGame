---
bijgewerkt: 2026-11-07
besluiten:
  - .docs/game-design/brainstorm/beloning/besluit.md
  - .docs/game-design/brainstorm/onboarding/besluit.md
---

# Voortgang en beloning

## Samenvatting
De speler ziet zijn voortgang op vier manieren: een **titel of rang** die meegroeit, **kleur** die terugkomt in de beelden uit Overzij, een **logboek** dat zich vult met het verhaal, en een **communicator** die steeds meer kan.

## Uitwerking

| Beloning | Wanneer | Wat |
| :--- | :--- | :--- |
| Titel of rang | Bij grote momenten (een wachter wakker, een seizoensfinale) | De speler groeit in het verhaal |
| Kleur | Bij elke ontwaakte wachter en bevrijde plek | De grijze beelden en foto's uit Overzij kleuren in (de kaart van het erf is al in kleur) |
| Logboek | Bij elke aanwijzing, elk bericht, elke wachter | Een pagina erbij; het verhaal van Elra ontstaat |
| Functie van de communicator | Op vaste verhaalmomenten | Nieuwe beweging, ledkleur per wachter, berichten inspreken (microfoon), camera, en meters die na reparatie weer werken. De luidspreker werkt vanaf het begin (computerstem) (het apparaat: [`communicator.md`](communicator.md)) |
| Goud | Bij elke gehaalde opdracht | Het bericht is aangekomen |

## Regels voor het verhaal en de AI
- Speel één functie tegelijk vrij en laat de wachter uitleggen wat die doet.
- Gebruik in opdrachten alleen functies die al vrij zijn.
- Houd de pagina over Elra leeg of onleesbaar tot de onthulling.

## Voor de implementatie
- Per speler: titel, vrijgespeelde functies, logboekpagina's.
- Een logboekscherm in de app.
- Functies van de communicator per speler aan- en uitzetten.

## Nog open
- Volgorde waarin functies vrijkomen.
- Privacy van stem en camera: `.docs/open-vragen/stem-en-camera-privacy.md`.
