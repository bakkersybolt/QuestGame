# Doel

- **Het idee:** een quest-game ("QuestGame" is een werknaam) die spelers naar buiten stuurt, in een zelf afgebakend speelveld zoals de tuin of de wijk. Binnen krijgt de speler een hoofdstuk van een doorlopend AI-verhaal met een quest. Daarna gaat het spel op slot. Buiten meet een zelfgebouwde controller (ESP32 met sensoren) of de quest echt is uitgevoerd. Terug thuis synchroniseert de controller, de AI beoordeelt het resultaat en het volgende hoofdstuk gaat open.
- **Het probleem:** kinderen van ongeveer 8 tot 12 jaar, in eerste instantie de eigen kinderen, blijven binnen achter een scherm hangen, en "ga eens naar buiten" werkt niet.
- **Hoe het nu gaat:** bestaande buitengames zoals Pokémon GO lossen dat maar half op, want buiten kijk je juist naar je telefoon. QuestGame draait dat om: het scherm staat binnen, en het spel gaat alleen verder als de speler echt buiten is geweest.
- **Succes (proof-of-concept):**
  1. **Speelveld:** een ouder tekent in minder dan 5 minuten een speelveld op de kaart (bijv. tuin plus straat) en ziet daarin locaties uit OpenStreetMap die een quest kan gebruiken (speeltuin, bankje).
  2. **Verhaal en quest** (sprint 8, na de onboarding): met één klik maakt Claude een kort hoofdstuk en een quest uit de vaste catalogus. De quest is altijd geldig en meetbaar (bijv. "ren 3 keer 20 seconden"), en dat lukt bij 10 van 10 pogingen.
  3. **Buiten-tijd:** na een rondje buiten geeft de controller aan óf en hoelang de speler buiten was, met hooguit 1 à 2 minuten afwijking van de echte tijd.
  4. **Rennen herkennen:** de controller onderscheidt rennen van lopen en stilstaan, en telt rennen in minstens 8 van 10 testrondjes goed.
  5. **Onboarding** (toegevoegd 2026-11-07): een kind van 8 doorloopt de opening (vinden, inloggen met de code, de eerste opdracht, het eerste halve bericht van Wian; stap 1–9 uit `.docs/game-design/brainstorm/onboarding/besluit.md`) zonder uitleg van een volwassene.
- **Kernprincipes:**
  - **Buiten zonder telefoon:** de speler neemt alleen de controller mee. Die meet of de quest echt is gedaan (beweging, camera, GPS).
  - **De game sluit zichzelf af:** na elk hoofdstuk gaat het spel op slot, en verder spelen kan pas nadat de taak buiten is gedaan.
  - **Een doorlopend AI-verhaal:** Claude kiest uit een vaste catalogus van quest-types die de controller kan meten, geeft gestructureerde quests terug en verwerkt via een verhaalgeheugen wat de speler buiten deed in het vervolg.

## Het volledige concept (na de PoC)

- **Controller:** bewegingssensor en camera zijn de belangrijkste manieren om quests te controleren (rennen, springen, stilstaan, fotoquests). GPS bewaakt de grens van het speelveld met een waarschuwingszone en een rood lampje, en maakt quests als "ren van A naar B" mogelijk.
- **Buiten-score:** binnen of buiten wordt per minuut bepaald met een score die meerdere signalen combineert: het aantal GPS-satellieten, het wifi-signaal van thuis, en temperatuur en vochtigheid vergeleken met het echte weer (Open-Meteo). Licht telt in de PoC niet mee (er is geen lichtsensor; besluit 2026-11-07); het komt later als extra term uit de camera (`brightness`).

## Buiten de PoC (voorlopig)

Het slot op het spel, GPS-grensbewaking met het rode lampje, de camera en fotoquests, en het doorlopende verhaalgeheugen horen bij het concept, maar komen pas na de proof-of-concept. Zie ronde 8.
