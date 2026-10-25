---
aangemaakt: 2026-10-25
bron: gebruiker
prioriteit: laag
bestanden:
  - frontend/src/lib/help/
  - frontend/src/content/help/__tests__/docs.spec.ts
  - frontend/package.json
---

# Hulpartikelen al tijdens het werk controleren, niet pas bij de commit

## Wat

Zorg dat een fout in een hulpartikel al tijdens het werk zichtbaar wordt. Twee delen:

1. De frontmatter-parser van de hulpartikelen accepteert ook een lijst die Prettier over twee regels zet
   (`keywords:` met de lijst `[...]` ingesprongen op de volgende regel).
2. De hulpcontrole (`src/content/help/__tests__`) draait mee in `npm run lint`, of in de standaardcontrole die
   agents na een fase draaien.

## Waarom

Bij de speelveld-editor zette `prettier --write src/` een lange `keywords`-regel om naar twee regels. De parser
las daarna een lege lijst ("keywords is leeg"). Dat bleek pas bij de commit-hook, niet bij `npm run lint` of de
gewone tests. Een subagent loopt er zo pas op het laatste moment tegenaan.

## Aanpak

1. De parser in `frontend/src/lib/help/` uitbreiden (of een echte YAML-parser gebruiken), met een test voor de
   lijst over twee regels.
2. De hulpcontrole toevoegen aan het `lint`-script, of noemen in de controlestap van de skills.
