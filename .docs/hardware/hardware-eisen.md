# Hardware-eisen

De brug tussen **game-design** en **hardware**. Elke eis hier komt voort uit een game-design-besluit en beschrijft *wat* de communicator moet kunnen, niet *hoe*. De hardware-assistent werkt de eisen uit in [`brainstorm/`](brainstorm/) en [`design-docs/`](design-docs/README.md).

## Afspraken

- **Toevoegen:** de game-designer voegt een eis toe met status `nieuw` en een link naar de bron. Wie een eis toevoegt, geeft hem het volgende vrije nummer.
- **Uitwerken:** de hardware-assistent zet de status op `in brainstorm` en daarna op `uitgewerkt`, met een link in de kolom "Uitgewerkt in".
- **Teruggelegd:** past een eis niet (te groot, te duur, te veel stroom), dan krijgt hij status `teruggelegd` en komt er een open vraag in [`../open-vragen/`](../open-vragen/) met `bron: hardware-assistent`. De game-designer beslist dan opnieuw.
- **Statussen:** `nieuw` · `in brainstorm` · `uitgewerkt` · `teruggelegd` · `vervallen`
- **Fase:** `PoC` = nodig voor de eerste versie · `later` = na de PoC, maar wel ruimte voor reserveren.

## Vaste randvoorwaarden

Deze gelden voor elke keuze, uit het game-design en het technische ontwerp:

- **Vorm:** een staaf van ongeveer **20 × 4 cm** (expeditiemodel), met lantaarnkop, draairing, rooster, duimknop, symboolstrook en onderkant met klepje. Bron: [`communicator.md`](../game-design/design-docs/communicator.md). *Stand hardware (2026-10-27): symboolstrook vervallen, draairing voorlopig vervangen door een keypad 1x4; zie [behuizing-basis](brainstorm/behuizing-basis/besluit.md).*
- **Dragen:** in een **holster aan de riem, kop omhoog**, en in de hand. Lichtmeting (camera) en GPS-antenne moeten bij de kop zitten en in de holster vrij zicht hebben.
- **Maken:** de meeste onderdelen worden **3D-geprint**.
- **Gebruikers:** kinderen van **8–12 jaar**, buiten: valt, krijgt spatwater en vuil, moet tegen een stootje kunnen.
- **Alles zit er vanaf het begin in:** functies worden in het verhaal stap voor stap **vrijgespeeld** door de firmware, niet door onderdelen toe te voegen. Bron: [`voortgang-en-beloning.md`](../game-design/design-docs/voortgang-en-beloning.md).
- **Stand-alone buiten:** geen telefoon, geen verbinding nodig tijdens een rondje; synchroniseren gebeurt thuis via wifi. Bron: [`03-hardware-en-koppeling.md`](../ontwerp/03-hardware-en-koppeling.md).
- **Speeltijd:** 1 à 2 uur op een batterijlading; de bewegingssensor meet continu. Opladen via **USB-C** ("de communicator moet rusten").
- **Privacy:** GPS berekent alleen **afstand** op het apparaat; geen posities of route bewaren of versturen. Voor stem en camera: [`stem-en-camera-privacy.md`](../open-vragen/stem-en-camera-privacy.md).

## Eisen

| # | Eis (wat moet de communicator kunnen) | Fase | Bron | Status | Uitgewerkt in |
| :--- | :--- | :--- | :--- | :--- | :--- |
| HW-01 | **Beweging herkennen:** rennen, sprinten, stilstaan, springen, rondjes draaien, sluipen, op één been balanceren, de communicator hoog houden | PoC (deels later) | [`quests.md`](../game-design/design-docs/quests.md), [beloning](../game-design/brainstorm/beloning/besluit.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-02 | **Stappen tellen** (de rivier laten stromen) | later | [`quests.md`](../game-design/design-docs/quests.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-03 | **Afstand meten met GPS:** naar een questdoel rennen, van A naar B, langs drie doelen; alleen afstand op het apparaat. Ook aantal satellieten voor de buiten-score | PoC (afstand later) | [`quests.md`](../game-design/design-docs/quests.md), [sensoren](../open-vragen/sensoren-communicator.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-04 | **Geluidsniveau meten** (doodstil zijn, ijs) | later | [sensoren](../open-vragen/sensoren-communicator.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-05 | **Spreken en luisteren:** korte berichten inspreken en een reactie horen, achter het rooster | later | [beloning](../game-design/brainstorm/beloning/besluit.md), [`communicator.md`](../game-design/design-docs/communicator.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-06 | **Licht meten:** zonnige plek of schaduwplek, en buiten-score. *Sinds 2026-10-27 via de camera (belichting); LTR390 vervallen* | PoC | [sensoren](../open-vragen/sensoren-communicator.md), [buiten-score zonder UV](../open-vragen/buiten-score-zonder-uv.md) | in brainstorm | [behuizing-basis](brainstorm/behuizing-basis/besluit.md), [componenten](design-docs/componenten.md) |
| HW-07 | **Temperatuur en vocht meten:** buiten-score, regenbonus (water) | PoC | [sensoren](../open-vragen/sensoren-communicator.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-08 | **Lantaarnkop gloeit rondom** in de kleur van de wachter (RGB), goed zichtbaar buiten | PoC | [`communicator.md`](../game-design/design-docs/communicator.md), [lampje](../open-vragen/lampje-op-communicator.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-09 | **Symboolstrook:** vijf lampjes, één per wachter. *Vervallen 2026-10-27 (besluit Sybolt): plek nodig voor het keypad; hoe de speler gewekte wachters ziet staat in de [open vraag](../open-vragen/draairing-of-keypad-communicator.md)* | PoC | [`communicator.md`](../game-design/design-docs/communicator.md) | vervallen | [behuizing-basis](brainstorm/behuizing-basis/besluit.md) |
| HW-10 | **Draairing met voelbare klikjes** om af te stemmen op een wachter. *Modulino Knob past niet; testset voorlopig met keypad 1x4* | PoC | [`communicator.md`](../game-design/design-docs/communicator.md), [draairing of keypad](../open-vragen/draairing-of-keypad-communicator.md) | in brainstorm | [behuizing-basis](brainstorm/behuizing-basis/besluit.md), [componenten](design-docs/componenten.md) |
| HW-11 | **Duimknop:** kort drukken = rondje starten of stoppen; lang drukken = praten | PoC | [`communicator.md`](../game-design/design-docs/communicator.md), [knop](../open-vragen/knop-op-controller.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-12 | **Camera** in de lantaarnkop (lens in de punt, door het gat van de led-ring): "kijken naar de andere kant". *Sinds 2026-10-27 ook lichtmeter (HW-06)* | lichtmeter PoC, foto later | [foto](../open-vragen/foto-van-de-andere-kant.md), [`communicator.md`](../game-design/design-docs/communicator.md) | in brainstorm | [behuizing-basis](brainstorm/behuizing-basis/besluit.md), [componenten](design-docs/componenten.md) |
| HW-13 | **Inlogcode op de communicator** waarmee de speler inlogt in de app | PoC | [`verhaal.md`](../game-design/design-docs/verhaal.md) | nieuw | |
| HW-14 | **Opladen en speeltijd:** USB-C achter een klepje, 1–2 uur spelen | PoC | [`communicator.md`](../game-design/design-docs/communicator.md), [`03`](../ontwerp/03-hardware-en-koppeling.md) | in brainstorm | [componenten](design-docs/componenten.md) (testset) |
| HW-15 | **Behuizing:** past in ~20 × 4 cm, 3D-print, stootrand, spatwater, oog voor polskoord, holster | PoC | [`communicator.md`](../game-design/design-docs/communicator.md) | in brainstorm | [behuizing-basis](brainstorm/behuizing-basis/besluit.md), [behuizing](design-docs/behuizing.md) (concept) |
