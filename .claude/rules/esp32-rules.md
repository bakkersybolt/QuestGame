---
paths:
  - "firmware/{src,include,lib,test}/**/*.{cpp,h,hpp}"
  - "firmware/platformio.ini"
---

# ESP32 C++ & PlatformIO

## Niet blokkeren

- Gebruik geen `delay()` van meer dan een paar milliseconden in `loop()`: tijdens een delay worden wifi, sensoren en de watchdog niet bediend. Gebruik timers op basis van `millis()` of FreeRTOS-taken met `vTaskDelay()`.
- Geef wachtlussen een maximale duur, zodat de watchdog niet afgaat.

## Geheugen

- Vermijd dynamische allocatie in lussen (`new`, `malloc`, het aaneenrijgen van `String`). Dat fragmenteert de heap en leidt na uren tot crashes. Gebruik vaste buffers of `char[]`.
- Gebruik ArduinoJson v7 met `JsonDocument`.
- Log `ESP.getFreeHeap()` bij geheugenintensief werk zoals JSON of wifi.
- Houd na het verbinden minstens 50 KB heap vrij: TLS vraagt 40–50 KB tijdens het verbinden, NimBLE ongeveer 60 KB.

## Taken en callbacks

- Callbacks van esp-mqtt en NimBLE draaien in een andere FreeRTOS-taak. Kopieer daar alleen gegevens naar een wachtrij of buffer en doe het werk in `loop()`.
- Elke module heeft `begin()` en een niet-blokkerende `maintain()`/`update()`; `main.cpp` roept ze aan.

## Contract

- Berichten bouw en lees je alleen met `lib/contract/` (`messages.h`). Geen losse JSON-strings of topicnamen in `src/`.
- Een wijziging in berichten of commando's: skill `device-koppeling`. Compileer `env:dev` en `env:prod` en draai `pio test -e native`.
- Een commando krijgt altijd een ack; harde grenzen (maximale duur, bereik) controleert de firmware zelf.

## Geheimen

- Wifi, broker en het account van het apparaat staan in NVS (`config_store`), ingesteld via `tools/provision_device.py` of BLE. Nooit in de broncode, ook niet "even om te testen".

## Serieel

- De baudrate is 115200, gelijk aan `monitor_speed` in `platformio.ini`.
- Log met `LOG_INFO`/`LOG_WARN`/... (`remote_log.h`): dat gaat naar USB én MQTT. Regels die met `{` beginnen zijn voor `serial_console` (JSON); gebruik dat niet voor gewone logs.
