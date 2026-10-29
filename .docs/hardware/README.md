# Hardware

De werkplaats voor de **hardware van de communicator**. Hier werkt de hardware-assistent (het Claude-project "QuestGame – Hardware"). Wat de communicator in het spel moet kunnen, staat in [`../game-design/`](../game-design/README.md); het technische ontwerp en de firmware-afspraken staan in [`../ontwerp/03-hardware-en-koppeling.md`](../ontwerp/03-hardware-en-koppeling.md).

## Mappen en bestanden

| Pad | Wat |
| :--- | :--- |
| [`CONTEXT.md`](CONTEXT.md) | Startpunt van elk gesprek met de hardware-assistent: rol, leesvolgorde, afspraken |
| [`hardware-eisen.md`](hardware-eisen.md) | De brug met game-design: randvoorwaarden en eisen, met bron en status |
| [`design-docs/`](design-docs/README.md) | De hardwarekeuzes per thema (`componenten.md`, `voeding.md`, `behuizing.md`, `stuklijst.md`, …) |
| [`brainstorm/`](brainstorm/) | Per onderwerp een map met de brainstorm en het `besluit.md` |

## Werkwijze: van game-design naar hardware

```text
game-design-besluit  →  hardware-eisen.md (nieuw)  →  hardware/brainstorm/<onderwerp>/besluit.md  →  hardware/design-docs/<thema>.md  →  Claude Code (ontwerp/03 en firmware)
                                      ↑                                         │
                                      └──── open-vragen/ (bron: hardware-assistent) ←── past niet
```

1. **Eis binnen.** Een game-design-besluit dat de hardware raakt, levert een eis op in `hardware-eisen.md` met status `nieuw`.
2. **Brainstormen.** Start een gesprek in het hardwareproject en koppel `.docs` via "Add folder".
3. **Besluiten.** Rond af met `brainstorm/<onderwerp>/besluit.md` volgens het template hieronder.
4. **Vastleggen.** Werk het design-doc voor het thema bij en zet de eisen in `hardware-eisen.md` op `uitgewerkt`.
5. **Terugleggen.** Past een eis niet, dan wordt het een open vraag voor de game-designer.
6. **Implementeren.** In Claude Code: "Lees `.docs/hardware/design-docs/<thema>.md` en werk `ontwerp/03-hardware-en-koppeling.md` en de firmware-planning bij."

## Template: besluit

```markdown
---
aangemaakt: JJJJ-MM-DD
status: besloten | concept
onderwerp: <korte naam>
eisen: [HW-01, HW-03]
vastgelegd_in:
  - .docs/hardware/design-docs/<thema>.md
---

# <Onderwerp>: besluit

## Vraag
Welke eisen, en wat moest er gekozen worden?

## Besluit
Wat we gekozen hebben, met type en leverancier waar dat al vastligt.

## Kaders
- **Wel:** …
- **Niet:** …

## Overwogen en afgewezen
| Optie | Waarom niet |
| :--- | :--- |

## Berekeningen
Stroombudget, afmetingen, pinnen, I2C-adressen: wat het besluit onderbouwt.

## Gevolgen voor de game
Wat de speler merkt, en of een eis niet (helemaal) gehaald wordt.

## Input voor Claude Code
Wat er in `ontwerp/03` en de firmware moet veranderen (functioneel, geen code).

## Open vragen
Wat nog niet besloten is (ook als bestand in `.docs/open-vragen/`).
```

## Template: design-doc

```markdown
---
bijgewerkt: JJJJ-MM-DD
eisen: [HW-01, HW-03]
besluiten:
  - .docs/hardware/brainstorm/<onderwerp>/besluit.md
---

# <Thema>

## Samenvatting
De keuze in een paar zinnen, zoals die nu is.

## Onderdelen
| Onderdeel | Type | Aansluiting | Stroom | Afmeting | Prijs (indicatie) | Leverancier |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |

## Opbouw
Hoe het in elkaar zit en in de behuizing past.

## Voor de implementatie
Wat Claude Code moet weten voor `ontwerp/03` en de firmware.

## Nog open
Wat nog niet besloten is.
```
