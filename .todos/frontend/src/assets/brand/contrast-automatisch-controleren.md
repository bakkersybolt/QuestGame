---
aangemaakt: 2026-10-24
bron: agent
prioriteit: middel
bestanden:
  - frontend/src/assets/brand/tokens.css
  - .claude/rules/design-rules.md
---

# Contrast van de tokens automatisch controleren in de frontendtests

## Wat

Voeg een vitest toe die `frontend/src/assets/brand/tokens.css` leest, de oklch-waarden per thema (`:root` en
`.dark`) omrekent naar sRGB en de WCAG-contrastverhouding controleert voor de paren uit de kleurentabel in
`.claude/rules/design-rules.md`: tekst ≥ 4,5:1, niet-tekst (grens, markers, schakelaar) ≥ 3:1.

## Waarom

In sprint 1 rekenden track B en de agent van het vuurrood-besluit het contrast elk met een eigen script in hun
scratchpad uit. Een vaste test maakt een te zwakke kleur meteen zichtbaar, ook voor een volgende kleurwijziging.

## Aanpak

oklch → OKLab → lineair sRGB → relatieve luminantie; de paren als tabel in de test, met een korte uitleg in
`design-rules.md`.
