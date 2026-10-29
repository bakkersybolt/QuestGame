---
aangemaakt: 2026-10-29
bron: gebruiker
prioriteit: middel
bestanden:
  - firmware/test/test_provisioning/test_main.cpp
  - firmware/src/main.cpp
  - firmware/src/serial_console.cpp
---

# Native test: het langste instelbericht past in de USB- en regelbuffer

## Wat

Een native test die het langst mogelijke instelbericht bouwt (alle velden van `DeviceConfig` op maximale lengte, met
`ota_password`) en controleert dat het kleiner is dan de USB-ontvangstbuffer (1024 in `main.cpp`) en de regelbuffer
van `serial_console` (768). Zet beide grootten als constante in een header die de test kan gebruiken.

## Waarom

In sprint 4 paste het instelbericht met het OTA-wachtwoord niet in de standaardbuffer van 256 B van de USB van de S3.
`provision_device.py` kreeg daardoor "geen antwoord", en dat zag je alleen op de echte hardware (verbetervoorstel 2 in
het sprintverslag van sprint 4).
