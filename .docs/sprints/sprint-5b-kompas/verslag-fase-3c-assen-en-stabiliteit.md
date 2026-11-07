# Sprint 5b – fase 3c: Assen en stabiliteit (verslag)

Wat er in deze fase gebeurde. De stand staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 3c".

- **Modus:** sequentieel (toegevoegd tijdens de hardwarestop)
- **Periode:** 2026-11-07
- **Resultaat:** klaar; de assenmeting op het bord staat nog open (todo `.todos/firmware/src/kompas-hardwaretest-afronden.md`)

## Aanleiding

De gebruiker meldde dat de naald veel sprong. De leider mat met de live-stream (5 Hz, firmware 0.6.1): stil rechtop
± 1° (70 s), maar in de hand bij 20° kantelen slingerde de koers 30–80° en viel hij in ~20 % van de berichten weg. De
eerste meting mislukte omdat de instructie (twee delen op tijd) niet duidelijk was; de tweede (één handeling, 40 s) wel.

## Agents

### Fase-agent

- **Gebouwd:** diagnose in de live-stream (`mag_x/y/z_ut`, `acc_x/y/z`, `tilt_deg`; live-array 20 items, todo opgelost),
  `tools/compass_axes.py` (zoekt de assenomzetting uit de constante hoek tussen veld en zwaartekracht, controleert ook
  de kalibratie), `MAG_AXES` in `pins.h`, gyro- en complementair filter (`lib/compass/src/compass_filter.*`, meten op
  ~40 Hz, gyro-nulpunt leren, 1 s vasthouden bij uitval), `components::republish()` na kalibreren en uitlijnen, de kaart
  Kompas toont stand en uitkomst, simulator gelijkgetrokken. Firmware 0.6.2.
- **Tests:** native 92/92 (`test_compass` 42), `test_compass_axes.py` (17).
- **Controles:** op `e67fadb` pytest 915, ruff, lint, `vue-tsc --build --force`, build, vitest 598, e2e 26/26, pio
  dev/prod/ota (flash 18,1 %).
- **Commits:** `8786619`, `c6f775d`, `3319efb`, `21316ba`, `919b670`, `eb0d220`, `7097a63`, `e67fadb`.
- **Op het bord:** 0.6.2 online, stil sd 0,25°, `tilt_deg` 0,2°, heap ~220 KB, ~40 metingen/s. Veld 51,4 µT, maar ~140°
  met "omhoog" in plaats van ~157°: asfout, rest-offset of bureaustoring.
- **Analyse:** de wiskunde klopt bij gelijke assen; dat de assen gelijk zijn is niet bewezen. Het wegvallen kwam van de
  ongefilterde versnelling (> 50° kanteling bij handbewegingen).

## Leider

- Metingen gedaan met een eigen opnamescript in de scratchpad.
- **Gebruiker:** met 0.6.2 wijst de ring het noorden netjes aan. De assenmeting kon de gebruiker nu niet doen; vastgelegd
  als todo.

## Werkwijze

- **Ging goed:** meten met de live-stream gaf binnen een paar minuten een duidelijke diagnose (stil goed, kantelen
  fout) in plaats van gissen.
- **Ging minder:**
  - De native tests gebruikten een zelfbedacht sensormodel en konden de asaanname van fase 2 nooit vangen.
  - Instructies aan de gebruiker met tijdvakken werkten niet zonder klok; één handeling of een tabel met stopwatch werkte
    wel.
- **Verbetervoorstellen:**
  1. Een echte opname van de hardware (`compass_axes.py --save`) als fixture in de repo en in een test afspelen.
  2. Bij elke nieuwe sensor in het fundament al ruwe diagnosewaarden in de live-stream zetten.
  3. Meetinstructies aan de gebruiker als één handeling of als tabel met stopwatch.
