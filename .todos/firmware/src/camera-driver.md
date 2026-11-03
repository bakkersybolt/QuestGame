---
aangemaakt: 2026-11-03
bron: agent (onderdelen-overzicht)
prioriteit: middel
bestanden:
  - firmware/src/sensors.cpp
  - .docs/hardware/design-docs/aansluitschema.md
---

# Camera aan de praat: voeding (AXP313A), esp_camera en lichtmeting

## Wat

Firmware 0.3.0 spreekt de OV2640 alleen aan: XCLK kort aan op GPIO 45 en het product-id lezen. De echte driver
(`esp_camera` met `sccb_i2c_port = 0`, zie §5 van het aansluitschema) en de lichtmeting via AEC/AGC ontbreken nog.
Meldt de controller "camera-voeding (AXP313A) staat nog uit", dan is het bord V1.1 of ouder: zet de cameravoeding
eerst aan (registers van de AXP313A; de DFRobot-bibliotheek staat niet in de PlatformIO-registry).

## Waarom

De gebruiker meldde op 2026-11-03 dat alles werkt behalve de camera. De bordversie (§7 van het aansluitschema) is
nog niet gecontroleerd; dat is de eerste stap.
