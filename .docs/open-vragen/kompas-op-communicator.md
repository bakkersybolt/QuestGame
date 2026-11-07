---
aangemaakt: 2026-10-27
bron: hardware-assistent
blokkeert: kan wachten
gerelateerd:
  - .docs/hardware/brainstorm/hardware-stack/besluit.md
  - .docs/game-design/design-docs/quests.md
  - .docs/game-design/design-docs/communicator.md
  - .docs/sprints/sprint-5b-kompas/bouwplan.md
  - .docs/ontwerp/03-hardware-en-koppeling.md
---

# Hoe gebruiken we het kompas van de communicator in het spel?

## Context

De communicator krijgt een kompas (magnetometer, op hetzelfde bordje als de bewegingssensor). Sybolt wil dit gebruiken bij speurtochten. Het kompas meet alleen richting, geen positie, dus het past binnen de privacyregel.

Aandachtspunten:
- Na het inbouwen moet het kompas één keer gekalibreerd worden (rondjes draaien met de communicator). Dat kan een spelmoment zijn.
- Het kompas werkt het best als de communicator vlak of rechtop gehouden wordt; de bewegingssensor corrigeert voor kantelen.
- Het is een nieuwe functie die in het verhaal vrijgespeeld kan worden.

## Opties

1. **Speurtocht-opdrachten met richting:** "Richt de kop naar het noorden en loop 20 stappen", of de kop gloeit feller als je de goede kant op kijkt. Combineert kompas, stappenteller en GPS-afstand.
2. **Kalibratie als ritueel:** de speler "stemt de communicator af" door rondjes te draaien; daarna komt de kompasfunctie vrij.
3. **Alleen intern gebruiken:** het kompas helpt de software (bijv. betere bewegingsherkenning), zonder eigen opdrachten.

## Wat er al gebouwd is (sprint 5b, 2026-11-07)

Een eerste technisch antwoord, deels optie 1 en 2. Het spelgebruik zelf is nog niet beslist.

- **De ring als kompasnaald**, per communicator in te stellen op #9 Apparaten (kaart Kompas): "Uit", "Noorden" (ijsblauw licht naar het noorden) of "Doel van de opdracht" (goud licht naar de plek van de open opdracht; binnen de straal pulseert de ring groen; zonder GPS-fix loopt een zwak goud licht rond). Het laatste doel blijft in de communicator bewaard, dus het werkt ook zonder wifi.
- **Questtype `go_to_place`** ("Ga naar {plek}. Volg het licht van je communicator.", straal 5–30 m). Nu alleen als testopdracht van de beheerder op #9; het verhaal geeft hem nog niet (sprint 8), en beoordelen of het kind er was volgt in sprint 6.
- **Kalibratie** met "Kompas kalibreren" op #9: 20 s rondjes en achtjes, de ring toont de voortgang. Nog geen spelmoment of ritueel.
- **Kantelcorrectie** met de bewegingssensor en de afwijking van het noorden (+2,5°).
- **Privacy:** de GPS-positie blijft in het geheugen van de communicator; alleen afstand en peiling naar het doel gaan naar de app (zie `.docs/ontwerp/08-randvoorwaarden-en-scope.md`). Dat wijkt af van "het kompas meet alleen richting" in de context hierboven: voor het doel gebruikt de communicator nu wel zijn positie.

Open voor de game-designer: of en hoe het kind het kompas in het verhaal krijgt (vrijspelen, kalibratie als ritueel, richting-opdrachten zoals "kijk naar het noorden en loop 20 stappen"), en een kompasweergave voor het kind op #2/#11.

## Besluit

_Nog open (game-designer)._
