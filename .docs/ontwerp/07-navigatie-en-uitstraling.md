# Navigatie en uitstraling

- **Navigatie:** een bovenbalk met de speler-onderdelen "Avontuur" (#2) en "Verhaal" (#3). Rechts staat een tandwiel "Beheer", dat een menu opent met Speelveld (#5), Rondjes (#6), Apparaten (#9), Instellingen (#8) en Help. Zo staat het spel centraal en zit beheer uit het zicht, zonder extra slot. Op een telefoon klapt de balk in tot een hamburgermenu.
- **Startpunt:** #2 Avontuur, direct na het openen of inloggen.
- **Apparaten:** eerst een tablet of laptop (binnen, op de bank of aan tafel). Alles moet bruikbaar blijven op een telefoon, voor de beheerder tijdens het testen.
- **Uitstraling:** een episch avontuur, een mix van **LEGO Ninjago** (dramatische donkere achtergronden, elementkleuren, goud) en **Pokémon GO** (een heldere kaart, felle ronde kaarten en knoppen). Een quest voelt als een missie die je ontvangt. Uitnodigend, niet kinderachtig. Het is inspiratie, geen kopie: geen logo's, figuren of namen van LEGO of Pokémon.
- **Kleuren:** palet "nacht-rood-goud". Standaard donker; een lichte modus volgt dezelfde tokens.
  - **Achtergrond:** diep nachtpaars-blauw, bijna zwart.
  - **Hoofdkleur (primary):** vuurrood.
  - **Accent:** goud, voor titels, beloningen en "quest gehaald".
  - **Elementkleuren per quest-type:** vuurrood voor `run_intervals`, ijsblauw voor `stand_still` en jadegroen (natuur) voor `be_outside`. Elke quest-kaart krijgt de kleur van zijn type.
- **Lettertypen:** **Cinzel** (vet) voor koppen, hoofdstuktitels en grote knoppen. **Nunito** voor de lopende tekst, groot en ruim gezet voor het verhaal.
- **Vormen:** ronde hoeken (`--brand-radius: 1rem`), dikke randen, een lichte gloed rond actieve elementen en grote aanraakvlakken voor de tablet.
- **Kaart (#5):** heldere kaarttegels, met plekken als ronde icoontjes in hun eigen kleur.
- **Beheerschermen:** dezelfde kleuren en lettertypen, maar rustiger en compacter.

## Kleuren en lettertype (startwaarden voor de tokens)

Besloten: de tokens, lettertypen, `design-rules.md` en `design-guard.json` worden in **sprint 1** in de code gezet met de skill `design-system` (modus "Uitstraling vastleggen"), niet tijdens de ontwerpsessie. Deze waarden zijn het startpunt; het contrast (minstens 4,5:1) wordt daar gecontroleerd.

| Token | Waarde (voorlopig) | Waarvoor |
| :--- | :--- | :--- |
| `--brand-bg` | `oklch(0.16 0.03 270)` | Achtergrond, nachtpaars-blauw |
| `--brand-surface` | `oklch(0.22 0.04 270)` | Kaarten |
| `--brand-ink` | `oklch(0.96 0.01 90)` | Tekst, warm wit |
| `--brand-ink-muted` | `oklch(0.72 0.03 260)` | Gedempte tekst |
| `--brand-primary` | `oklch(0.62 0.22 28)` | Vuurrood, hoofdactie; tekst erop wit |
| `--brand-accent` | `oklch(0.82 0.15 85)` | Goud; tekst erop nachtblauw |
| nieuw: `--brand-element-fire` | gelijk aan primary | `run_intervals` |
| nieuw: `--brand-element-ice` | `oklch(0.80 0.10 220)` | `stand_still` |
| nieuw: `--brand-element-nature` | `oklch(0.72 0.16 165)` | `be_outside` |
| `--brand-success` | goud of jade (te kiezen in sprint 1) | "Quest gehaald" |
| `--brand-radius` | `1rem` | Basisradius |

- **Lettertypen:** `@fontsource-variable/cinzel` voor koppen (`--font-heading`) en `@fontsource-variable/nunito` voor de lopende tekst (`--brand-font-sans`). Dit wijkt af van de huidige regel "één lettertype" in `design-rules.md`; die regel wordt in sprint 1 aangepast.
- **Donker thema:** standaard aan. Dat vraagt de stappen onder "Donker thema gekozen?" in de skill `design-system`, waaronder het weghalen van de `dark:`-regel uit `design-guard.json`.
- **Dichtheid:** ruim voor de spelerschermen (#2–#4), compact voor de beheerschermen (#5–#9).
