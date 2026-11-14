---
aangemaakt: 2026-11-14
bron: brainstorm metingen-statuspagina
blokkeert: kan wachten (plak 35 bouwt zonder energiewijziging)
gerelateerd:
  - .docs/ontwerp/09-metingen.md
  - .docs/ontwerp/04-datamodel.md
---

# Mag de energie veranderen als oude rondjes opnieuw worden berekend?

## Context

Op #12 Metingen kan de beheerder nieuwe spelinstellingen op alle rondjes toepassen, zonder tijdgrens. Nu verandert herberekenen alleen de meting, `fraction` en `passed`, nooit de energie of de opdrachten. Daardoor kan een rondje na herberekenen "gehaald" heten terwijl het kind er destijds minder energie voor kreeg, of andersom.

## Opties

1. **Energie nooit achteraf** (zoals nu): de tijdlijn toont het verschil, het kind merkt niets. Eenvoudig en voorspelbaar.
2. **Alleen erbij, nooit eraf:** levert een rondje na herberekenen meer op, dan komt het verschil erbij (met een bericht); minder blijft staan.
3. **Volledig opnieuw afspelen:** energie, opdrachten en vervolgopdrachten worden vanaf het eerste rondje opnieuw berekend. Klopt altijd, maar de meter kan zakken en verhaalmomenten kunnen verschuiven.

Aanbeveling: optie 1 voor de PoC; optie 2 als het afstellen vaak in het nadeel van het kind uitpakt.

## Besluit

Nog open. Tot een besluit bouwt plak 35 optie 1.
