---
onderwerp: Firmware
categorie: onderdeel
trefwoorden: [firmware, esp32, platformio, pio, flashen, compileren, c++, nvs, ble, mdns, led, native tests, partitie]
code:
  - firmware/
bijgewerkt: start
---

# Firmware

De ESP32-firmware in C++ (PlatformIO, Arduino-framework) in `firmware/`. Ze verbindt met de broker en spreekt het contract; zie [Koppeling met de hardware](koppeling.md).

## Hoe het werkt

Elke module doet één taak en blokkeert nooit; `src/main.cpp` roept ze aan vanuit `loop()`.

| Module | Taak |
| :--- | :--- |
| `config_store` | Instellingen (wifi, broker, account) in NVS; blijven staan bij flashen |
| `serial_console` | Instellen via USB (`tools/provision_device.py`), `hello` en fabrieksinstellingen |
| `ble_provisioning` | Instellen via BLE; staat uit tot het ontwerp erom vraagt |
| `wifi_link` | Wifi, opnieuw verbinden met oplopende pauze |
| `mqtt_link` | Broker (esp-mqtt): last will, TLS, opnieuw verbinden, wachtrij voor commando's |
| `broker_discovery` | Alleen `env:dev`: broker zoeken via mDNS als het opgeslagen adres niet werkt |
| `commands` | Commando uitvoeren en een ack sturen |
| `remote_log` | Logs naar USB en naar `devices/<id>/log` |
| `status_led` | Led: snel knipperen = niet ingesteld, langzaam = verbinden, korte puls = verbonden |
| `lib/contract`, `lib/provisioning` | Berichten bouwen en lezen, zonder Arduino-code (native getest) |

## Bouwen en flashen

| Wat | Commando |
| :--- | :--- |
| Compileren | `cd firmware && pio run` (`-e prod` voor productie) |
| Flashen | `appcreator flash` in de projectroot (`--env prod`) |
| Tests op de laptop | `cd firmware && pio test -e native` |
| Instellen | `backend/.venv/bin/python tools/provision_device.py --name "<naam>"` |

`appcreator dev` toont de USB-uitvoer als `[esp32]` en laat de poort los tijdens flashen en instellen.

## Beheer en valkuilen

- Het platform staat vast in `platformio.ini` (`espressif32 @ 7.1.3`, Arduino 2.x). Overstappen doe je bewust (skill `esp32-development`).
- Partities: `min_spiffs.csv` (twee app-partities van 1,9 MB, voor updates via OTA). TLS en BLE samen passen daarin.
- Fabrieksinstellingen: stuur `{"factory_reset":true}` via de seriële monitor.

## Zie ook

- [Koppeling met de hardware](koppeling.md)
