---
paths:
  - "frontend/src/**/*.vue"
---

# Stijlregels

Deze regels houden elk scherm in dezelfde stijl. De skill `design-system` legt de uitstraling vast en neemt ontwerpen over; werk dit bestand daarbij bij.

## Karakter

Een episch avontuur voor kinderen van 8 tot 12, uitnodigend maar niet kinderachtig: dramatische donkere nacht, vuurrood en goud (sfeer LEGO Ninjago), met heldere, ronde kaarten en knoppen (sfeer Pokémon GO). Inspiratie, geen kopie: geen logo's, figuren of namen. Vooral voor een tablet of laptop binnen; alles werkt ook op een telefoon. Bron: `.docs/ontwerp/07-navigatie-en-uitstraling.md`.

## Kleur en typografie

- Kleuren, hoekradius en lettertypen staan alleen in `frontend/src/assets/brand/tokens.css`. `frontend/src/assets/index.css` koppelt ze aan de thema-klassen.
- **Twee thema's met dezelfde namen:** donker (standaard, klasse `dark` op `<html>`) en licht (`:root`). De keuze zit in het menu **Beheer** (`useTheme`). Elk paar tekst/achtergrond haalt in beide thema's minstens 4,5:1; controleer dat bij elke nieuwe kleur.
- Gebruik in componenten alleen thema-klassen. Nooit een vaste kleur: geen hex, geen `bg-[#…]`, geen Tailwind-paletkleur (`bg-blue-500`, `text-white`). Mist er een kleur, voeg dan een token toe in `tokens.css` (in `:root` én `.dark`) en koppel hem in `index.css`.
- `dark:`-varianten mogen, maar alleen als een thema-klasse het echt niet oplost; de tokens wisselen al per thema.

| Klasse | Waarvoor |
| :--- | :--- |
| `bg-background`, `bg-card`, `bg-muted` | Achtergrond (nachtpaars-blauw), kaarten, verzonken vlakken |
| `text-foreground`, `text-muted-foreground` | Tekst (warm wit), gedempte tekst |
| `bg-primary text-primary-foreground` | Vuurrood als vlak: de hoofdactie, met witte tekst erop. Ook `border-primary` en de plekken en grens op de kaart |
| `text-primary-ink` | Vuurrood als tekst op `background`, `card` of `muted`: links, labels boven een kop, de knopvariant `link`. In CSS `var(--primary-ink)` |
| `bg-accent text-accent-foreground` | Goud als vlak: medaillons, beloningen, gekozen menu-item |
| `text-highlight` | Goud als tekst: merk, titels, hoofdstukken, het actieve menu-item |
| `text-success`, `bg-success/10` | Goud (`success`) voor gelukt, zoals "Quest gehaald" |
| `text-warning` | Iets waar de gebruiker nog iets mee moet |
| `text-destructive`, `bg-destructive text-destructive-foreground` | Fouten en verwijderen |
| `bg-element-fire/-ice/-nature` + `text-element-*-foreground` | Kleur per quest-type: vuur `run_intervals`, ijs `stand_still`, natuur (jade) `be_outside`. Alleen voor quests; jade is nergens anders voor |
| `bg-element-water/-wind` + `text-element-*-foreground` (en `var(--element-*)` in SVG) | Kleur van de wachters en het maatje: water (diepblauw), wind (lavendel); vuur en ijs delen hun token met de quest-types |

- **Rode tekst = `text-primary-ink`**, nooit `text-primary`: in het donkere thema is `primary` een diep vlakrood dat wit draagt en op de nachtachtergrond te weinig contrast heeft. Tekst óp een rood vlak is `text-primary-foreground`.
- **Lettertypen:** Cinzel (`font-heading`) voor koppen, hoofdstuktitels, het merk en grote knoppen, vet en met `tracking-wide`. Nunito (`font-sans`, standaard) voor alle lopende tekst. Geen ander lettertype.
- **Vormen:** ronde hoeken vanaf `--brand-radius: 1rem` (`rounded-lg` en groter; spelerkaarten `rounded-2xl`/`rounded-3xl`), dikke randen (`border-2`) en een lichte gloed (`shadow-md`, `ring-accent/30`) rond wat actief of belangrijk is.

## Dichtheid

- **Spelerschermen** (Avontuur, Verhaal): ruim. Grote koppen (`text-3xl` tot `md:text-5xl`), tekst `text-lg leading-relaxed`, kaarten `p-6`/`md:p-12`, knoppen minstens `h-11` (aanraakvlak tablet).
- **Beheerschermen** (Speelveld, Apparaten, Help): rustiger en compact. Koppen `text-2xl font-bold`, kaarten `p-4`/`p-5`, `gap-4`, gewone knoppen.
- Pagina: de inhoud staat in `<main>` van `App.vue` (`max-w-6xl`, `px-4 md:px-6`); een scherm kiest zelf een smallere `max-w-*`.

## Navigatie

- De bovenbalk (`components/layout/AppHeader.vue`) toont het merk en de schermen met `meta.navGroup: 'player'`. Het tandwiel **Beheer** (`AdminMenu.vue`) toont de schermen met `navGroup: 'admin'`, de themaschakelaar en **Uitloggen** (alleen als het wachtwoord aan staat). Onder 768 px staat alles in het hamburgermenu (`MobileMenu.vue`).
- Een nieuw scherm in de navigatie: zet `meta.nav` en `meta.navGroup` in `router/routes.ts`; de menu's volgen vanzelf.
- `/inloggen` heeft geen navigatie.

## Bouwstenen

Bouw schermen uit deze bouwstenen; maak geen eigen variant van iets dat hier al staat. Mist er iets, breid dan de bouwsteen uit of voeg er een toe in `frontend/src/components/common/` en zet hem in deze tabel.

| Bouwsteen | Wanneer |
| :--- | :--- |
| `FormAlert` (`components/common/`) | Algemene fout van een formulier, boven de verzendknop (`formError` van `useFormFeedback`) |
| `Button` (`components/ui/button`) | Elke knop; `default` voor de hoofdactie, `outline` of `ghost` voor de rest, `destructive` voor verwijderen. Grote spelerknop: `size="lg"` met `font-heading h-11` |
| `Input`, `Label`, `Form*` (`components/ui/`) | Formuliervelden, met vee-validate (skill `vue-shadcn`) |
| `Alert` (`components/ui/alert`) | Melding in een scherm die geen formulierfout is |
| `Card` (`components/ui/card`) | Kaart in een beheerscherm |
| `DropdownMenu`, `Sheet` (`components/ui/`) | Menu's (tandwiel **Beheer**, hamburgermenu); zie `components/layout/` |
| `Toaster` (`components/ui/sonner`) | Korte bevestiging na een actie (`toast.success(...)`), en fouten buiten een formulier |

Andere shadcn-vue-componenten installeer je met `frontend/scripts/shadcn-add.sh <naam>` (skill `vue-shadcn`).

## Verboden

Deze regels worden automatisch bewaakt door `frontend/design-guard.json` (test `src/test/__tests__/design-guard.spec.ts` en, als het project die heeft, de lint-hook na elke bewerking). Ze gelden niet in `src/components/ui/`, `src/assets/` en tests.

- Losse hex-kleuren (`color: #fff`, `{ color: '#fff' }`).
- Willekeurige Tailwind-kleuren (`bg-[#…]`, `text-[oklch(…)]`).
- Tailwind-paletkleuren (`bg-blue-500`, `text-white`, `border-black`): die volgen het thema niet.
- `text-primary` en `color: var(--primary)` als tekstkleur: gebruik `text-primary-ink` (of `var(--primary-ink)`). Deze regel geldt ook in `src/components/ui/`.

Verandert een regel bewust, pas dan dit bestand én `design-guard.json` aan.

## Controle

- Bekijk elk nieuw of gewijzigd scherm op 390 px (telefoon) en 1280 px (desktop) breed, in het donkere én het lichte thema: niets valt buiten beeld, niets overlapt, knoppen zijn te raken, alles is leesbaar.
- Probeer een nieuwe uitstraling eerst in de ontwerpomgeving (`/_ontwerp`, alleen in `npm run dev`, map `frontend/src/design/`); daar zit ook een themaknop.
- `cd frontend && npm run lint && npm run build && npm run test` slaagt, inclusief de stijlbewaking.

## Paneelstijl (spelerschermen van de communicator)

De schermen #10, #2 en #11 gebruiken de paneelstijl uit `frontend/src/assets/brand/panel.css` (besluit onboarding, 2026-11-12): `panel-scene`, `MetalPlate` (`components/player/`), `panel-label`, `panel-bezel` + `panel-glass` met `panel-screen-amber` (berichten) of `panel-screen-green` (displays), `panel-key` (`-red`, `-green`, `-main`), `panel-lamp`, `panel-dial` en `panel-defect`. Deze stijl is een apparaat en volgt het thema niet; de kleuren staan alleen in `panel.css`.
