---
aangemaakt: 2026-10-24
bron: agent
prioriteit: middel
bestanden:
  - .claude/skills/vue-shadcn/SKILL.md
---

# Skill vue-shadcn bijwerken voor het donkere thema en Cinzel/Nunito

## Wat

De skill `vue-shadcn` zegt nog "geen donkere modus" en noemt Inter als lettertype. Sinds sprint 1 heeft de app een
donker (standaard) en licht thema via `.dark` en `useTheme.ts`, en Cinzel (koppen) en Nunito (tekst). Werk de skill
bij zodat hij naar `.claude/rules/design-rules.md` verwijst. Een skillwijziging vraagt akkoord van de gebruiker.

## Waarom

Gemeld door track B van sprint 1. Een agent die de skill volgt, zou nu `dark:`-klassen of Inter verwachten.
