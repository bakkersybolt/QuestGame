---
aangemaakt: 2026-10-24
bron: agent
blokkeert: kan wachten
gerelateerd:
  - .docs/ontwerp/07-navigatie-en-uitstraling.md
  - frontend/src/assets/brand/tokens.css
  - .docs/sprints/sprint-1-basis-speelveld/bouwplan.md
---

# Mag de tekst op vuurrode knoppen in het donkere thema nachtblauw zijn in plaats van wit?

## Context

Track B (sprint 1, fase 2) zette de tokens. In `07-navigatie-en-uitstraling.md` staat bij `--brand-primary`
"Vuurrood, hoofdactie; tekst erop wit", en het besluit in het bouwplan eist in beide thema's minstens 4,5:1.

Vuurrood wordt in de app op twee manieren gebruikt: als vlak met tekst erop (`bg-primary text-primary-foreground`,
knoppen) en als tekstkleur op de achtergrond (`text-primary`: links, de knopvariant `link`, labels). In het
donkere thema kan één rood niet aan beide eisen voldoen:

- witte tekst op rood haalt 4,5:1 alleen als het rood donker genoeg is (relatieve luminantie ≤ 0,183);
- rode tekst op de nachtachtergrond (`oklch(0.16 0.03 270)`) haalt 4,5:1 alleen als het rood licht genoeg is
  (luminantie ≥ 0,193).

De startwaarde `oklch(0.62 0.22 28)` haalt met wit ongeveer 4,4:1 en op de achtergrond ongeveer 4,2:1.

Tijdelijk gekozen: optie 1, zie `frontend/src/assets/brand/tokens.css` (`.dark`: `--brand-primary`
`oklch(0.68 0.2 32)` met `--brand-on-primary` nachtblauw, 6,2:1 beide kanten). In het lichte thema blijft de
tekst op rood wit (5,9:1).

## Opties

1. **Nachtblauwe tekst op een helderder vuurrood in het donkere thema (aanbevolen)**: beide gebruiken halen
   ruim 4,5:1, zonder extra tokens of wijzigingen in andere schermen. Knoppen ogen fel en "gloeiend", met
   Cinzel in donkere letters.
2. **Witte tekst op een dieper rood, plus een apart token voor rode tekst** (bijv. `text-primary-ink`): wit
   blijft, maar elke plek met `text-primary` (o.a. de hulpschermen en de shadcn-knop `link`) moet om, en een
   nieuwe ontwikkelaar kan de verkeerde klasse kiezen.
3. **Witte tekst op rood en `text-primary` alleen voor grote tekst**: haalt de eis van 4,5:1 niet voor gewone
   tekst; past niet bij het besluit in het bouwplan.

## Besluit

_Nog open._
