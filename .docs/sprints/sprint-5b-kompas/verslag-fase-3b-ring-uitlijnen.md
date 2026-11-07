# Sprint 5b – fase 3b: Ring uitlijnen (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder
"Stand na fase 3b".

- **Modus:** sequentieel (toegevoegd na fase 3)
- **Periode:** 2026-11-07
- **Resultaat:** klaar, op de hardwarestop na

## Aanleiding

Bij de voorbereiding van de hardwarestop meldde de gebruiker dat het kompasbordje verticaal in de koker zit en dat de
oriëntatie van de led-ring onbekend is. De firmware van fase 2 rekende de naald als koers van +x van een plat bordje
plus een vaste `RING_LED0_DEG`; dat werkt niet bij een verticaal bordje. Besloten: uitlijnen via de app.

## Agents

### Fase-agent

- **Branch:** `sprint/5b-kompas`
- **Gebouwd:** commando `align_ring` in het contract (drie bestanden), firmware 0.6.1 (uitlijning in `lib/compass`,
  routine in `src/compass`, NVS `ring_align`, commando's), simulator, knoppen op de kaart Kompas, hulpartikel, e2e-stap,
  ontwerp `03`, `docs/beheer.md`.
- **Tests:** `test_compass` 9 nieuw (verticaal langs +x/+y, ondersteboven, 20° in 5 richtingen < 3°, > 50° → NaN,
  90° draaien → 2 leds verder), contract, simulator, kaart- en viewspec, e2e.
- **Controles:** op `f055eae` pytest 893, ruff, lint, `vue-tsc --build --force`, build, vitest 594, e2e 26/26 (één run),
  pio dev/prod/ota (flash 18,0 %), native 79/79.
- **Commits:** `ff2803d`, `1e41460`, `ecd9b6d`, `153e5e5`, `f055eae`.
- **OTA:** 0.6.1 op firebeetle, online. `align_ring` start/cancel/confirm en de foutgevallen gecontroleerd; gemeten as
  = +x van het bordje (klopt met de verticale montage). Kompas teruggezet op `off`.
- **Afwijkingen:** `confirm` gebruikt de al bijgehouden laatste seconde; geen `busy` bij uitlijnen tijdens kalibreren.
- **Vastgelopen op:** de woordgrens van 250 voor hulpartikelen (pas ontdekt toen vitest faalde); fake timers in de
  kaartspec.

## Leider

- **Voorgelegd aan de gebruiker:** de aanpak (uitlijnen via de app, gekozen) en de ligging van de ring (haaks op de
  koker).
- **Controles:** HEAD = testcommit `f055eae`, werkmap schoon.
- **Todo's / open vragen:** geen nieuwe.

## Werkwijze

- **Ging goed:** het probleem kwam vóór de hardwarestop boven, doordat de checklist concreet vroeg welke led oplicht.
  Met OTA en `watch_device.py` kon de agent het uitlijnen zelf op het echte bord controleren.
- **Ging minder:** de montage van het kompasbordje in de behuizing stond niet in het ontwerp, dus de firmware van fase 2
  ging uit van een plat bordje. Dat kostte een extra fase.
- **Verbetervoorstellen:**
  1. Bij een hardwaresprint met sensoren die van de ligging afhangen (kompas, versnelling): in mode 1 vragen hoe het
     onderdeel in de behuizing zit, en dat vastleggen in `.docs/hardware/`.
  2. De woordgrens van hulpartikelen (250) in de werkafspraken zetten.
