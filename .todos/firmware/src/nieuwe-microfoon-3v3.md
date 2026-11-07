---
aangemaakt: 2026-11-07
bron: gebruiker (debug-diagnose)
prioriteit: middel
bestanden:
  - firmware/src/audio.cpp
  - firmware/src/pins.h
  - .docs/hardware/design-docs/aansluitschema.md
---

# Microfoon vervangen door een module die op 3,3 V werkt

## Wat

- De M5 PDM-unit (SPM1423) krijgt op het dev-bord wel een klok, maar de datalijn wisselt nooit (diag op 2026-11-07, firmware 0.4.1: klok ~3000 wisselingen per 2 ms, data 0, bij beide draadvolgordes).
- Volgens M5Stack hoort de unit op 5 V; hij hangt nu aan 3V3. De gebruiker bestelt een andere microfoonmodule die op 3,3 V werkt en laat de huidige zo.
- Als de nieuwe module er is:
  - het aansluitschema bijwerken (§3, §4, §7);
  - bij een ander type (bijv. I2S in plaats van PDM) ook `audio.cpp`, `pins.h` en `micDiag()`.

## Hoe te controleren

Zet op de Debug-tab bij **Microfoon** de diagnose aan. Werkt de module, dan geeft `running` 1, `level_dbfs` ligt tussen −70 en −30, en `min` en `max` verschillen.
