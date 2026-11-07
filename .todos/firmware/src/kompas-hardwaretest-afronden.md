---
aangemaakt: 2026-11-07
bron: sprint-5b-kompas
prioriteit: middel
bestanden:
  - firmware/src/pins.h
  - tools/compass_axes.py
---

# Kompas: hardwaretest afronden

## Wat

Bij de hardwarestop van sprint 5b werkte de stand "Noorden" goed genoeg met firmware 0.6.2. Deze stappen staan nog open
(de gebruiker kon ze niet doen):

1. **Assenmeting:** `backend/.venv/bin/python tools/compass_axes.py firebeetle --seconds 90 --save /tmp/assen.csv`,
   weg van bureau en metaal. Rechtop 2× rond draaien, dan 45° naar voren, achteren, links en rechts gekanteld 1× rond,
   en op zijn zij 1× rond (zelf rond draaien, de communicator in die stand vasthouden). Geeft de tool een regel voor
   `MAG_AXES` die afwijkt van `{1, 2, 3}`: in `firmware/src/pins.h` zetten, OTA, en de ring opnieuw uitlijnen. Meldt hij
   "kalibreer opnieuw": eerst kalibreren, verder van metaal.
2. **Schuin houden:** ± 20° kantelen; het licht blijft ongeveer op het noorden.
3. **Buiten met een doel:** stand "Doel van de opdracht", testopdracht naar een plek ≥ 30 m verderop: zonder fix zwak
   rondlopend goud, met fix wijst goud naar de plek, de kaart toont de afstand, binnen de straal pulseert de ring groen,
   zonder wifi blijft hij wijzen. "Testopdracht stoppen" → de kop.
4. `RING_CLOCKWISE` controleren (draait het licht de goede kant op mee?).

## Waarom

Stil op het bureau stond het veld onder ~140° met "omhoog" in plaats van de verwachte ~157° (NL). Dat kan een asfout,
een rest-offset van de kalibratie of een storing bij het bureau zijn. Een asfout of rest-offset geeft vooral fouten bij
kantelen. De gebruiker bevestigde alleen dat het noorden rechtop netjes werd aangewezen.
