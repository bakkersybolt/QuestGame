# Game-design

De werkplaats voor **gameplay, wereld en verhaal** van QuestGame. Hier werkt de game-designpartner (het Claude-project "QuestGame – Brainstorm"). Het technische ontwerp staat in [`../ontwerp/`](../ontwerp/README.md); de bouwvolgorde in [`../sprints/`](../sprints/overzicht.md).

## Mappen en bestanden

| Pad | Wat |
| :--- | :--- |
| [`CONTEXT.md`](CONTEXT.md) | Startpunt van elk gesprek met de game-designpartner: rol, leesvolgorde, afspraken |
| [`game-bible.md`](game-bible.md) | De kern: het spel in het kort, vaste regels, wat nog open is, en het besluitenlog |
| [`design-docs/`](design-docs/README.md) | Uitgewerkt game-design per thema (`wereld.md`, `personages.md`, `quests.md`, …) |
| [`brainstorm/`](brainstorm/) | Per onderwerp een map met de brainstorm en het `besluit.md` |

## Werkwijze: van brainstorm naar game-design

```text
brainstorm/<onderwerp>/besluit.md  →  game-bible.md en/of design-docs/<thema>.md  →  Claude Code (ontwerp/ en sprints/)
```

1. **Brainstormen.** Start een gesprek in het project en koppel `.docs` via "Add folder". Verkennen en opties afwegen mag rommelig; notities kunnen in `brainstorm/<onderwerp>/`.
2. **Besluiten.** Rond af met `brainstorm/<onderwerp>/besluit.md` volgens het template hieronder.
3. **Vastleggen.**
   - Raakt het besluit de **kern** (wereld, toon, vaste regels)? Werk dan `game-bible.md` bij.
   - Moet het onderwerp **uitgewerkt** worden? Maak of werk een document bij in `design-docs/` en verwijs ernaar vanuit de game bible.
   - Zet het besluit altijd in de tabel **"Besluiten"** van de game bible.
   - Raakt het besluit de **hardware** van de communicator? Voeg dan een eis toe aan [`../hardware/hardware-eisen.md`](../hardware/hardware-eisen.md) met status `nieuw`. De hardware-assistent werkt hem uit in [`../hardware/`](../hardware/README.md).
   - Wat nog open is, gaat naar [`../open-vragen/`](../open-vragen/) in het bestaande format. Vragen met `bron: hardware-assistent` zijn eisen die hardwarematig niet passen en een nieuw game-design-besluit nodig hebben.
4. **Implementeren.** In Claude Code: "Lees `.docs/game-design/design-docs/<thema>.md` (en het besluit in `brainstorm/<onderwerp>/`) en vertaal het naar het ontwerp en sprintdoelen."

Een **besluit** legt vast *wat* we kozen en *waarom*. Een **design-doc** beschrijft *hoe het spel nu is* voor dat thema, en wordt bijgewerkt bij elk nieuw besluit.

## Template: besluit

```markdown
---
aangemaakt: JJJJ-MM-DD
status: besloten | concept
onderwerp: <korte naam>
vastgelegd_in:
  - .docs/game-design/game-bible.md
  - .docs/game-design/design-docs/<thema>.md
---

# <Onderwerp>: besluit

## Vraag
Waar ging de brainstorm over, en waarom nu?

## Besluit
Wat we gekozen hebben, in een paar zinnen.

## Kaders
- **Wel:** …
- **Niet:** …

## Uitwerking voor gameplay en verhaal
Hoe het voelt voor de speler; voorbeelden van hoofdstukken of quests.

## Overwogen en afgewezen
Opties die we niet kozen, met de reden.

## Gevolgen voor het ontwerp
Welke ontwerpdocumenten of quest-typen dit raakt (zonder technische invulling).

## Gevolgen voor de hardware
Wat de communicator hiervoor moet kunnen (de eisen die naar `.docs/hardware/hardware-eisen.md` gaan), of "geen".

## Input voor Claude Code
Wat de implementatie moet kunnen, als functionele eisen. Geen code, geen sprintplan.

## Open vragen
Wat nog niet besloten is (ook als bestand in `.docs/open-vragen/`).
```

## Template: design-doc

```markdown
---
bijgewerkt: JJJJ-MM-DD
besluiten:
  - .docs/game-design/brainstorm/<onderwerp>/besluit.md
---

# <Thema>

## Samenvatting
Het thema in een paar zinnen, zoals het nu is.

## Uitwerking
De inhoud: beschrijvingen, regels, voorbeelden, tabellen.

## Regels voor het verhaal en de AI
Wat Claude bij het schrijven van hoofdstukken en quests moet weten of mag.

## Voor de implementatie
Wat de app of controller hiervoor moet kunnen (functioneel, zonder techniek).

## Nog open
Wat nog niet besloten is.
```
