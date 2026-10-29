---
aangemaakt: 2026-10-29
bron: gebruiker
prioriteit: middel
bestanden:
  - firmware/src/mqtt_link.cpp
  - firmware/src/main.cpp
  - firmware/scripts/ota_env.py
---

# Fixes uit sprint 4 terugzetten in de AppCreator-template

## Wat

Buiten deze repo, in AppCreator CLI (`/Users/sybolt/Development/AppcreatorCLI`):

- `mqtt_link.cpp`: het CA-certificaat alleen meegeven bij `mqtts://`/`wss://`, en een fout loggen als
  `esp_mqtt_client_init` `NULL` geeft (commit `1d15065` in dit project);
- `main.cpp`: `Serial.setRxBufferSize(1024)` vóór `Serial.begin` (`b964336`);
- als de template OTA krijgt: `--debug` weghalen bij espota, want dat print het wachtwoord (`fb9510b`);
- `appcreator flash`: vooraf controleren of er een ESP32 op USB hangt (met `find_serial_port` uit
  `tools/devtools.py`), in plaats van PlatformIO de Bluetooth-poort te laten kiezen;
- `appcreator flash` bij `--env ota` het pauzeren van de USB-monitor overslaan.

## Waarom

De bugs zitten in elk project dat AppCreator maakt. Ze vallen pas op met echte hardware en een lokale `mqtt://`-broker
(verbetervoorstel 9 in het sprintverslag van sprint 4).
