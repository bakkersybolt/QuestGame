# Navigatie en uitstraling

> **Let op (2026-10-28):** de uitstraling, kleuren en lettertypen hieronder (palet "nacht-rood-goud", Cinzel) komen uit sprint 1 en zijn **vervangen** door de [GQ-stijlgids](../game-design/design-docs/GQ-stijlgids.md) (stijl "Runen van Overzij"). Claude Code past de tokens in `frontend/src/assets/brand/tokens.css` en deze pagina daarop aan. Zie het [besluit](../game-design/brainstorm/visuele-stijl/besluit.md). De navigatie hieronder blijft geldig.

- **Navigatie:** een bovenbalk met de speler-onderdelen "Avontuur" (#2) en "Verhaal" (#3). Rechts staat een tandwiel "Beheer", dat een menu opent met Speelveld (#5), Rondjes (#6), Apparaten (#9), Instellingen (#8) en Help. Zo staat het spel centraal en zit beheer uit het zicht, zonder extra slot. Op een telefoon (onder 768 px) klapt de balk in tot een hamburgermenu.
  - **Gebouwd (sprint 1):** het menu toont alleen schermen die al bestaan. Nu is dat "Avontuur" in de bovenbalk (een tijdelijk startscherm) en in **Beheer** Speelveld, Apparaten en Help, plus de themaschakelaar ("Licht thema"/"Donker thema") en "Uitloggen" (alleen als het wachtwoord aan staat). Verhaal, Rondjes en Instellingen komen erbij zodra hun scherm er is. `/inloggen` heeft geen navigatie.
- **Startpunt:** #2 Avontuur, direct na het openen of inloggen.
- **Herzien na de onboarding (2026-11-07):** de speler (rol `player`) ziet **geen** app-bovenbalk: #2 Controlescherm en #11 Kaart hebben hun eigen bovenbalk uit de mockups (verbinding, "Wachtersnet", titel, menu met Kaart en Uitloggen). De beheerder ziet de bestaande bovenbalk met het beheermenu; "Avontuur" heet daar "Controlescherm". Startpunt van de speler is #2 na #10; zonder cookie toont `/` "Scan de QR-code op je communicator" met een kleine link "Beheer" naar #1. Spelerschermen zijn ontworpen voor een tablet liggend (1180 × 820), alleen in het donkere thema.
- **Apparaten:** eerst een tablet of laptop (binnen, op de bank of aan tafel). Alles moet bruikbaar blijven op een telefoon, voor de beheerder tijdens het testen.
- **Uitstraling:** een episch avontuur, een mix van **LEGO Ninjago** (dramatische donkere achtergronden, elementkleuren, goud) en **Pokémon GO** (een heldere kaart, felle ronde kaarten en knoppen). Een quest voelt als een missie die je ontvangt. Uitnodigend, niet kinderachtig. Het is inspiratie, geen kopie: geen logo's, figuren of namen van LEGO of Pokémon.
- **Kleuren:** palet "nacht-rood-goud". Standaard donker; een lichte modus volgt dezelfde tokens.
  - **Achtergrond:** diep nachtpaars-blauw, bijna zwart.
  - **Hoofdkleur (primary):** vuurrood.
  - **Accent:** goud, voor titels, beloningen en "quest gehaald".
  - **Elementkleuren per quest-type:** vuurrood voor `run_intervals`, ijsblauw voor `stand_still` en jadegroen (natuur) voor `be_outside`. Elke quest-kaart krijgt de kleur van zijn type.
- **Lettertypen:** **Cinzel** (vet) voor koppen, hoofdstuktitels en grote knoppen. **Nunito** voor de lopende tekst, groot en ruim gezet voor het verhaal.
- **Vormen:** ronde hoeken (`--brand-radius: 1rem`), dikke randen, een lichte gloed rond actieve elementen en grote aanraakvlakken voor de tablet.
- **Kaart (#5):** heldere kaarttegels, met plekken als ronde icoontjes (zie "Kaart (#5)" onder de tokens).
- **Beheerschermen:** dezelfde kleuren en lettertypen, maar rustiger en compacter.

## Kleuren en lettertype (gekozen tokens, sprint 1)

De tokens zijn in sprint 1 vastgelegd met de skill `design-system` in `frontend/src/assets/brand/tokens.css`: `.dark` is het donkere thema (standaard), `:root` het lichte, met dezelfde namen. Elk paar tekst/achtergrond haalt in beide thema's minstens 4,5:1. De regels voor componenten staan in `.claude/rules/design-rules.md`.

| Token | Donker (standaard) | Licht | Waarvoor |
| :--- | :--- | :--- | :--- |
| `--brand-bg` | `oklch(0.16 0.03 270)` | `oklch(0.97 0.012 270)` | Achtergrond, nachtpaars-blauw |
| `--brand-surface` | `oklch(0.22 0.04 270)` | `oklch(1 0 0)` | Kaarten |
| `--brand-surface-sunken` | `oklch(0.27 0.045 270)` | `oklch(0.93 0.018 270)` | Verzonken vlakken (`muted`, `secondary`) |
| `--brand-ink` | `oklch(0.96 0.01 90)` | `oklch(0.2 0.035 270)` | Tekst |
| `--brand-ink-muted` | `oklch(0.76 0.03 260)` | `oklch(0.46 0.035 265)` | Gedempte tekst |
| `--brand-hairline` | `oklch(0.34 0.045 270)` | `oklch(0.86 0.025 270)` | Randen en invoervelden |
| `--brand-primary` | `oklch(0.57 0.21 28)` | `oklch(0.52 0.2 28)` | Vuurrood als vlak: hoofdactie, plekken en grens op de kaart |
| `--brand-on-primary` | `oklch(0.99 0 0)` (wit) | `oklch(0.99 0 0)` (wit) | Tekst op vuurrood |
| nieuw: `--brand-primary-ink` | `oklch(0.7 0.19 32)` | `oklch(0.52 0.2 28)` (gelijk aan primary) | Vuurrood als tekstkleur op achtergrond, kaart en verzonken vlak (`text-primary-ink`): links, labels, knopvariant `link` |
| `--brand-accent` | `oklch(0.82 0.15 85)` | `oklch(0.82 0.15 85)` | Goud als vlak |
| `--brand-on-accent` | `oklch(0.16 0.03 270)` | `oklch(0.2 0.035 270)` | Tekst op goud |
| nieuw: `--brand-highlight` | `oklch(0.82 0.15 85)` | `oklch(0.5 0.11 75)` | Goud als tekst: merk, titels, actief menu-item |
| `--brand-success` | `oklch(0.82 0.15 85)` | `oklch(0.5 0.11 75)` | Goud, "quest gehaald" (besloten: goud, niet jade) |
| `--brand-on-success` | `oklch(0.16 0.03 270)` | `oklch(0.99 0 0)` | Tekst op succes |
| `--brand-warning` / `--brand-on-warning` | `oklch(0.78 0.15 60)` / nachtblauw | `oklch(0.52 0.14 55)` / wit | Waarschuwing |
| `--brand-error` | `oklch(0.7 0.18 22)` | `oklch(0.52 0.2 25)` | Fouten en verwijderen |
| nieuw: `--brand-on-error` | `oklch(0.16 0.03 270)` | `oklch(0.99 0 0)` | Tekst op een foutvlak |
| nieuw: `--brand-element-fire` / `--brand-on-element-fire` | gelijk aan primary / on-primary | gelijk aan primary / on-primary | `run_intervals` |
| nieuw: `--brand-element-ice` / `--brand-on-element-ice` | `oklch(0.8 0.1 220)` / nachtblauw | `oklch(0.5 0.12 235)` / wit | `stand_still` |
| nieuw: `--brand-element-nature` / `--brand-on-element-nature` | `oklch(0.72 0.16 165)` / nachtblauw | `oklch(0.5 0.11 165)` / wit | `be_outside`; jade is alleen hiervoor |
| `--brand-focus-ring` | `oklch(0.82 0.15 85)` (goud) | `oklch(0.52 0.2 28)` (rood) | Focusrand |
| `--brand-radius` | `1rem` | `1rem` | Basisradius |

"Nachtblauw" is `oklch(0.16 0.03 270)`, "wit" `oklch(0.99 0 0)`.

- **Vuurrood als vlak en als tekst (besluit sprint 1):** in het donkere thema kan één rood niet tegelijk witte tekst dragen en als tekst op de nachtachtergrond 4,5:1 halen. Daarom zijn het twee tokens: `--brand-primary` is een dieper rood met witte tekst erop (`bg-primary text-primary-foreground`, 4,8:1), en `--brand-primary-ink` is het rood voor tekst (`text-primary-ink`, minstens 5,2:1 op achtergrond, kaart en verzonken vlak). In het lichte thema zijn ze gelijk. `text-primary` als tekstkleur is verboden in `design-guard.json`. Als vlak (knoppen, plekken, de grens op de kaart) haalt het donkere rood minstens 3:1 tegen alle achtergronden en 4,8:1 tegen de lichte kaarttegels.
- **Kaart (#5):** de plekken zijn ronde icoontjes met een lucide-icoon per soort, in `primary` als ze aan staan en in `muted` als ze uit staan, in plaats van een eigen kleur per soort. Zo zijn er geen extra kleurtokens nodig. De OSM-kaarttegels blijven licht, ook in het donkere thema.
- **Lettertypen:** `@fontsource-variable/cinzel` voor koppen (`--brand-font-heading`, klasse `font-heading`) en `@fontsource-variable/nunito` voor de lopende tekst (`--brand-font-sans`). `design-rules.md` is daarop aangepast; Inter is verwijderd.
- **Donker thema:** standaard aan, met de keuze per browser onthouden (`localStorage`, sleutel `questgame-theme`). Een inline-script in `index.html` zet het thema vóór de eerste render. De `dark:`-regel is uit `design-guard.json`; daarvoor in de plaats verbiedt de bewaking Tailwind-paletkleuren.
- **Dichtheid:** ruim voor de spelerschermen (#2–#4), compact voor de beheerschermen (#5–#9).
