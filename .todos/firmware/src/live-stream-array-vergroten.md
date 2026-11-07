---
aangemaakt: 2026-11-07
bron: agent
prioriteit: laag
bestanden:
  - firmware/src/live_stream.cpp
  - firmware/src/sensors.cpp
  - firmware/src/compass.cpp
---

# Ruimte maken in de live-stream voor alle metingen

## Wat

`publishMeasurements()` in `firmware/src/live_stream.cpp` vult een vaste array `contract::Measurement items[10]`.
Sinds sprint 5b (kompas) is die precies vol: heap, psram_free, rssi, chip_temp_c (4) + accel_g, heading_deg (2,
`sensors::liveMeasurements`) + target_distance_m, target_bearing_deg (2, `compass::measurements`, alleen in stand
`target` met een GPS-fix) + mic_db (1, `audio::measurements`) + button_pressed (1) = 10.

Met `KEYPAD_ENABLED=1` komt `keypad_key` op plek 10 en valt `button_pressed` stil weg (de `if (count < 10)` slaat
hem over). Elke nieuwe live-meting duwt er nog een uit.

Vergroot de array (bijv. naar 14, met een constante in plaats van de losse `10`'s) en controleer dat het bericht nog
in `char payload[384]` past; laat `buildLive` falen zichtbaar loggen in plaats van stil niets te sturen.

## Waarom

Gezien in de integratie van sprint 5b ("Nog open (integratie)" in `.docs/sprints/sprint-5b-kompas/bouwplan.md`).
Nu nog geen probleem (het keypad staat uit), maar een meting die verdwijnt is lastig te vinden.

## Aanpak

Eén constante `LIVE_MAX_ITEMS` in `live_stream.cpp`; een native test op de lengte van een vol `live`-bericht met
alle sleutels tegen de buffergrootte (zoals `firmware/test/test_contract/`).
