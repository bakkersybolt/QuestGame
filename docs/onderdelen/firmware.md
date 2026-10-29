---
onderwerp: Firmware
categorie: onderdeel
trefwoorden: [firmware, esp32, esp32-s3, firebeetle, platformio, flashen, usb, nvs, mdns, led, ota, rollback, live, ntp, partitie, opstartreden]
code:
  - firmware/
bijgewerkt: sprint-4
---

# Firmware

De ESP32-firmware in C++ (PlatformIO, Arduino-framework) in `firmware/`, voor de FireBeetle 2 ESP32-S3 (16 MB flash, 8 MB PSRAM). Ze verbindt met de broker en spreekt het contract; zie [Koppeling met de hardware](koppeling.md).

## Hoe het werkt

Elke module doet één taak en blokkeert nooit; `src/main.cpp` roept ze aan vanuit `loop()`.

| Module | Taak |
| :--- | :--- |
| `config_store` | Instellingen (wifi, broker, account, OTA-wachtwoord) in NVS; blijven staan bij flashen |
| `serial_console` | Instellen via USB (`tools/provision_device.py`), `hello` en fabrieksinstellingen |
| `ble_provisioning` | Instellen via BLE; staat uit tot het ontwerp erom vraagt |
| `wifi_link` | Wifi, opnieuw verbinden met oplopende pauze |
| `mqtt_link` | Broker (esp-mqtt): last will, TLS, wachtrij voor commando's, `info` met IP en opstartreden |
| `broker_discovery` | Alleen `env:dev`: broker zoeken via mDNS als het opgeslagen adres niet werkt |
| `commands` | Commando uitvoeren (`blink`, `ping`, `live`) en een ack sturen; `live` tijdens een update krijgt de fout `busy` |
| `live_stream` | Live metingen op `live` (1–10 Hz, hooguit 300 s); stopt vanzelf, pauzeert tijdens OTA |
| `time_sync` | Klok via NTP (`pool.ntp.org`, Nederlandse tijd) |
| `ota_link` | Bijwerken via wifi (ArduinoOTA) en de enige plek die mDNS start |
| `boot_guard` | Rollback na een mislukte update; opstartreden (een reset via USB wordt `unknown`, de resetknop `power_on`) |
| `remote_log` | Logs naar USB en naar `devices/<id>/log` |
| `status_led` | Led: snel = niet ingesteld, langzaam = verbinden, korte puls = verbonden, dubbel = bijwerken |
| `lib/contract`, `lib/provisioning` | Berichten en instellen lezen, zonder Arduino-code (native getest) |

## Bouwen en flashen

| Wat | Commando |
| :--- | :--- |
| Compileren | `cd firmware && pio run` (standaard `dev`; `-e prod` voor productie) |
| Flashen via USB | `appcreator flash` in de projectroot (`--env prod`, `--port /dev/cu.usbmodem…`) |
| Bijwerken via wifi | `cd firmware && pio run -e ota -t upload` of `appcreator flash --env ota` |
| Tests op de laptop | `cd firmware && pio test -e native` |
| Instellen | `backend/.venv/bin/python tools/provision_device.py --name "<naam>"` |

`appcreator dev` (niet `./dev.sh`) toont de USB-uitvoer als `[esp32]` en laat de poort los tijdens flashen en instellen. Problemen met flashen of OTA: [Beheer](../beheer.md#problemen).

## OTA en rollback

`env:ota` bouwt hetzelfde als `dev` en uploadt met espota. `scripts/ota_env.py` leest `OTA_HOST` (bijv. `<device_id>.local`) en `OTA_PASSWORD` uit de `.env` in de projectroot; een shellvariabele gaat voor, `--upload-port` gaat voor `OTA_HOST`. Het wachtwoord komt op de controller via `provision_device.py`; zonder wachtwoord staat OTA uit.

Een nieuwe versie is pas goedgekeurd als MQTT verbonden is. Lukt dat niet binnen 120 s met wifi, of herstart hij tijdens die controle, dan start de vorige versie weer en meldt `info` `reset_reason: ota_rollback`. Testen kan met een build met `-D BOOT_GUARD_SELFTEST_FAIL=1`.

## Beheer en valkuilen

- Het platform staat vast in `platformio.ini` (`espressif32 @ 7.1.3`, Arduino 2.x). Overstappen doe je bewust (skill `esp32-development`).
- Partities: `partitions_16MB.csv`, twee app-partities van 6 MB (OTA met rollback), ~3,9 MB LittleFS en 64 KB coredump. NVS staat op de standaardplek.
- Tijdens het ontvangen van een update staat `loop()` stil; commando's wachten zolang.
- Fabrieksinstellingen: stuur `{"factory_reset":true}` via de seriële monitor.

## Zie ook

- [Koppeling met de hardware](koppeling.md)
