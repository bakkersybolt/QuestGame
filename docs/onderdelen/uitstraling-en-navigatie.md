---
onderwerp: Uitstraling en navigatie
categorie: onderdeel
trefwoorden: [thema, donker, licht, dark mode, tokens, kleuren, nacht-rood-goud, cinzel, nunito, lettertype, design tokens, menu, navigatie, bovenbalk, beheer, tandwiel, hamburgermenu, meta.nav, navGroup, design-guard, spelerschermen, layout, elementkleuren]
code:
  - frontend/src/assets/brand/tokens.css
  - frontend/src/assets/index.css
  - frontend/index.html
  - frontend/src/composables/useTheme.ts
  - frontend/src/components/layout/
  - frontend/design-guard.json
bijgewerkt: sprint-5
---

# Uitstraling en navigatie

Het palet "nacht-rood-goud" met Cinzel en Nunito, een donker en een licht thema, en de bovenbalk met het menu **Beheer**. Bedoeling en tokenwaarden: `.docs/ontwerp/07-navigatie-en-uitstraling.md`. De regels voor wie een scherm bouwt: `.claude/rules/design-rules.md`.

## Hoe het werkt

1. **Tokens:** `assets/brand/tokens.css` is de enige plek voor kleuren, radius en lettertypen. `:root` is het lichte thema, `.dark` het donkere, met dezelfde namen (`--brand-*`).
2. **Koppeling:** `assets/index.css` zet de tokens om naar de shadcn-variabelen en Tailwind-klassen (`bg-primary`, `text-primary-ink`, `text-highlight`, `bg-element-fire`, `font-heading`). Componenten gebruiken alleen die klassen.
3. **Thema kiezen:** `index.html` begint met `class="dark"`; een inline-script haalt die klasse weg als `localStorage['questgame-theme']` `light` is, vóór de eerste render (geen witte flits). `useTheme` (`theme`, `isDark`, `toggle`) bewaart de keuze onder dezelfde sleutel. Alles behalve `light` is donker.
4. **Navigatie:** `useNavigation.ts` bouwt de links uit de routes met `meta.nav`, gegroepeerd op `meta.navGroup`:

| Groep | Waar | Nu |
| :--- | :--- | :--- |
| `player` | Bovenbalk (`AppHeader.vue`) | Controlescherm |
| `admin` | Tandwiel **Beheer** (`AdminMenu.vue`) | Speelveld, Help, Apparaten, Rondjes, Instellingen, plus de themaschakelaar en **Uitloggen** (alleen als inloggen aan staat) |
| beide | Hamburgermenu onder 768 px (`MobileMenu.vue`) | alles |

Een scherm komt in het menu door `meta.nav` en `meta.navGroup` in `router/routes.ts`; het menu toont alleen schermen die bestaan. `/inloggen` heeft geen navigatie.

5. **Spelerschermen** (`meta.layout: 'player'`) hebben een eigen bovenbalk (`components/player/PlayerTopBar.vue`); `App.vue` toont de app-bovenbalk daar alleen voor de beheerder. Doel: donker thema op een tablet van 1180 × 820.

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Tokens (licht en donker) | `frontend/src/assets/brand/tokens.css` |
| Tailwind- en shadcn-koppeling, lettertypen | `frontend/src/assets/index.css` |
| Thema | `frontend/index.html`, `frontend/src/composables/useTheme.ts` |
| Bovenbalk en menu's | `frontend/src/components/layout/` |
| Stijlbewaking | `frontend/design-guard.json`, `frontend/src/test/__tests__/design-guard.spec.ts` |
| Ontwerpomgeving (alleen `npm run dev`) | `/_ontwerp`, `frontend/src/design/` |

## Beheer en valkuilen

- Een nieuwe kleur komt als token in `:root` én `.dark`, met minstens 4,5:1 contrast in beide thema's, en wordt gekoppeld in `index.css`. Elk element van de wachters heeft een token (`--brand-element-fire`, `-ice`, `-water`, `-wind`).
- Het palet van de spelerschermen is een open vraag: `.docs/open-vragen/palet-spelerschermen.md`.
- De stijlbewaking weigert hexkleuren, `bg-[#…]` en Tailwind-paletkleuren (`text-white`, `bg-blue-500`) buiten `components/ui/`, `assets/` en tests.
- Vuurrood heeft twee tokens: `--brand-primary` als vlak met witte tekst erop (`bg-primary text-primary-foreground`) en `--brand-primary-ink` als tekstkleur op de achtergrond (`text-primary-ink`, in CSS `var(--primary-ink)`). In het donkere thema is het vlakrood te donker voor tekst op de nachtachtergrond; in het lichte thema zijn ze gelijk. De stijlbewaking weigert `text-primary` en `color: var(--primary)`, ook in `components/ui/`.
- De OSM-kaarttegels blijven licht in het donkere thema; de bediening van Leaflet is wel leesbaar.

## Zie ook

- [Hulp in de app](hulp.md)
- [Architectuur](../architectuur.md)
