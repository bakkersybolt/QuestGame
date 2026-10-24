---
name: esp32-development
description: "Werkwijze voor ESP32-firmware met PlatformIO: compileren, flashen en de seriële monitor, een niet-blokkerende wifi-verbinding, de modules van de firmware, geheugen en TLS en het buiten de broncode houden van wachtwoorden. Gebruik bij elk werk aan de firmware in firmware/src/ of aan firmware/platformio.ini."
---

# ESP32-development

## PlatformIO

De firmware staat in `firmware/`. Voer de `pio`-commando's daar uit; PlatformIO staat niet altijd in het PATH, probeer dan `~/.platformio/penv/bin/pio`.

```bash
cd firmware
pio run -e dev            # compileren voor ontwikkeling (broker zoeken via mDNS, alle logs)
pio run -e prod           # compileren voor productie
pio test -e native        # tests van lib/ op de laptop, zonder ESP32
```

Flashen doet de gebruiker met `appcreator flash` in de projectroot: dat pauzeert het meelezen van `appcreator dev` op de USB-poort. De USB-uitvoer staat daarna in `appcreator dev` als `[esp32]`, de logs via MQTT als `[<device_id>]`.

Compileer na elke wijziging met **beide** omgevingen en draai de native tests. Flash niet zelf: vraag de gebruiker om te flashen en geef een checklist van wat hij moet zien. Voeg bibliotheken toe onder `lib_deps` in `[esp32]`; heeft `lib/` ze ook nodig, dan ook onder `[env:native]`.

### Platformversie

`platformio.ini` zet het platform vast op een versie (`espressif32 @ 7.1.3`, Arduino-framework 2.x). Werk die alleen bewust bij en compileer daarna alles opnieuw. Het officiële platform van PlatformIO levert het Arduino-framework 2.x; versie 3.x zit in de community-fork *pioarduino* (`platform = https://github.com/pioarduino/platform-espressif32/releases/download/<versie>/platform-espressif32.zip`). Daar veranderen API's (o.a. de configuratie van esp-mqtt, die `firmware/src/mqtt_link.cpp` al voor beide ondersteunt). Overstappen is een besluit voor de gebruiker; leg het voor.

## Modules

Elke module in `firmware/src/` doet één taak en blokkeert nooit; `main.cpp` roept ze aan vanuit `loop()`. De lijst staat bovenaan `main.cpp` en in `docs/onderdelen/firmware.md`. Nieuwe hardware (een sensor, een relais) krijgt een eigen module met `begin()` en een `maintain()` of `update()` die op `millis()` werkt.

- Berichten bouwen en lezen gebeurt alleen in `lib/contract/` (zonder Arduino-code, native getest). Een wijziging in het contract: skill `device-koppeling`.
- `mqtt_link` draait esp-mqtt in een eigen FreeRTOS-taak. Callbacks van esp-mqtt (en van NimBLE) kopiëren alleen gegevens en zetten ze in een wachtrij; het werk gebeurt in `loop()`. Roep vanuit zo'n callback nooit code aan die op de hoofdtaak rekent.
- `publish()` is veilig vanuit elke taak.

## Geheugen en TLS

- Budget: TLS kost tijdens het verbinden 40–50 KB heap, NimBLE ongeveer 60 KB. Houd na het verbinden minstens 50 KB vrij (`heap` in de telemetrie, `appcreator dev` toont het).
- Flash: `pio run` toont het gebruik. De partitie-indeling is `min_spiffs.csv` (1,9 MB per app, twee partities voor OTA). Boven 85 % eerst kijken wat er zo groot is, niet een andere indeling kiezen zonder overleg: dat wist de instellingen in NVS niet, maar wel OTA en SPIFFS-data.
- TLS controleert de broker tegen de Let's Encrypt-roots in `include/certs.h` (geldig tot 2035 en 2040). Een eigen certificaat of een andere CA hoort daar ook bij.

## Instellingen en wachtwoorden

Wifi, broker en het account van het apparaat staan **niet** in de broncode maar in NVS (`config_store`). Ze komen erin via `tools/provision_device.py` (USB) of BLE. Zet dus geen `secrets.h` met wachtwoorden in de firmware. Testgegevens voor een ontwikkelbord stel je in met het instelscript, niet in code.

## Periodiek werk

Gebruik hetzelfde patroon als de telemetrie in `firmware/src/main.cpp`: onthoud het tijdstip van de laatste uitvoering en vergelijk met `millis()`. Het verschil `millis() - vorige` blijft kloppen als `millis()` na ongeveer 49 dagen overloopt.

## Problemen opsporen

- **Herstart in een lus:** lees de reden in de seriële monitor. `Guru Meditation` wijst op een ongeldige pointer of een te kleine stack; een watchdog-reset op code die te lang blokkeert.
- **Crash na uren:** log `ESP.getFreeHeap()`. Een dalende waarde wijst op een geheugenlek of fragmentatie.
- **Upload mislukt:** controleer de kabel en de poort met `pio device list`. Sommige borden vereisen dat de BOOT-knop wordt ingedrukt tijdens het verbinden.
- **Verbindt niet met de broker:** lees `[esp32]` in `appcreator dev`. `MQTT fout` direct na wifi wijst op een verkeerd adres of wachtwoord (opnieuw instellen); bij `wss://` op TLS (klopt het domein, is de klok van de server goed?). In `env:dev` zoekt de firmware na 20 seconden zelf via mDNS.
- **Led knippert snel:** het apparaat is niet ingesteld. Fabrieksinstellingen: `{"factory_reset":true}` via de seriële monitor.
