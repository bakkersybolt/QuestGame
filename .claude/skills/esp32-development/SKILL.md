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

Flashen via USB doet de gebruiker met `appcreator flash` in de projectroot (bij meer poorten: `--port /dev/cu.usbmodem…`): dat pauzeert het meelezen van `appcreator dev` op de USB-poort. De USB-uitvoer staat daarna in `appcreator dev` als `[esp32]`, de logs via MQTT als `[<device_id>]`. `./dev.sh` toont die regels niet.

OTA: `appcreator flash --env ota` (of `pio run -e ota -t upload`) stuurt de build via ArduinoOTA naar `OTA_HOST`; `scripts/ota_env.py` leest `OTA_HOST` en `OTA_PASSWORD` uit de `.env` in de projectroot. `boot_guard` keurt een nieuwe firmware pas goed na een MQTT-verbinding en rolt anders na 120 s wifi terug.

Compileer na elke wijziging met **beide** omgevingen en draai de native tests. Agents mogen nieuwe firmware via OTA naar het **dev-bord** sturen met `appcreator flash --env ota` (host uit `OTA_HOST` in de `.env` in de projectroot), maar alleen na een geslaagde `pio run -e dev`, `pio run -e prod` en `pio test -e native`. Controleer daarna zelf dat de nieuwe versie draait en verbonden is: `firmware`, `online` en `reset_reason` van het apparaat (API `GET /api/v1/devices/<id>` of de tabel `devices`). Raakt de wijziging een onderdeel (sensor, microfoon, GPS, led-ring, …), lees dan ook de echte waarden af: zie "Controleren op het dev-bord". Nooit via USB flashen, nooit `-t erase`, nooit naar een ander apparaat dan `OTA_HOST`, nooit een testbuild met `BOOT_GUARD_SELFTEST_FAIL` zonder dat de gebruiker erom vraagt. Meld elke upload aan de gebruiker (versie en wat er veranderde). Werkt OTA niet (geen `OTA_HOST`/`OTA_PASSWORD`, bord onbereikbaar), vraag dan de gebruiker om te flashen. De eindtest op de hardware, met een checklist, blijft bij de gebruiker. Voeg bibliotheken toe onder `lib_deps` in `[esp32]`; heeft `lib/` ze ook nodig, dan ook onder `[env:native]`.

### Platformversie

`platformio.ini` zet het platform vast op een versie (`espressif32 @ 7.1.3`, Arduino-framework 2.x). Werk die alleen bewust bij en compileer daarna alles opnieuw. Het officiële platform van PlatformIO levert het Arduino-framework 2.x; versie 3.x zit in de community-fork *pioarduino* (`platform = https://github.com/pioarduino/platform-espressif32/releases/download/<versie>/platform-espressif32.zip`). Daar veranderen API's (o.a. de configuratie van esp-mqtt, die `firmware/src/mqtt_link.cpp` al voor beide ondersteunt). Overstappen is een besluit voor de gebruiker; leg het voor.

## Controleren op het dev-bord

Tests op de laptop vangen geen meetfouten in code die met hardware praat: een proef die de klok van de microfoon afsneed, slaagde voor elke test en meldde op het bord altijd "klok 0". Lees daarom na elke OTA-upload die een onderdeel raakt de echte waarden af, voordat je iets over de hardware concludeert of de gebruiker iets laat controleren.

1. **Versie omhoog.** Verhoog `FIRMWARE_VERSION` in `platformio.ini`, zodat je ziet dat de nieuwe build draait. Wacht tot `GET /api/v1/devices/<id>` die versie geeft met `"online": true`.
2. **Backend met jouw contract.** De backend die je aanspreekt moet het contract van jouw branch kennen. Start in je worktree een eigen backend op een poort uit 8201–8209. Bij het verbinden geeft die alle apparaten de rechten voor nieuwe topics.
3. **Diagnose aanzetten.** `POST /api/v1/devices/<id>/commands` met `{"name": "diag", "args": {"component": "<gps|microphone>", "seconds": 20}}`. Een onderdeel zonder diag lees je af via `live` (10 s) of de telemetrie.
4. **Aflezen** na ~10 s, uit het berichtenlogboek: `GET /api/v1/devices/<id>/messages?kind=diag&limit=5`, en `?kind=log` voor de logregels (met `component`). Controleer:
   - geen berichten met `"valid": false`;
   - geen oplopende fouttellers (`read_errors`, `i2s_errors`);
   - waarden binnen het verwachte bereik (tabel hieronder).
5. **Vastleggen.** Zet wat je verwachtte en wat je zag in je antwoord of faseverslag, met de belangrijkste waarden.
6. **Geen diag voor dit onderdeel?** Voeg de waarden die je nodig hebt eerst toe aan `diag` (skill `device-koppeling`), in plaats van te gissen uit logregels.

| Onderdeel | Werkt | Wijst op een probleem |
| :--- | :--- | :--- |
| GPS | `i2c_answers` 1, `module_id` 32, `read_errors` 0, `utc` loopt door | `utc` staat stil (module levert niets), `nmea_bytes` 0. Binnen 0 satellieten is normaal |
| Microfoon | `running` 1, `level_dbfs` tussen −70 en −30, `min` ≠ `max` | Een proef met klokwisselingen > 1000 maar data 0: de microfoon krijgt een klok maar antwoordt niet (voeding, aarde, draad) |

`diag` stopt vanzelf; houd `seconds` laag. Stop na afloop je eigen backend.

## Meekijken op het bord

Schrijf geen eigen MQTT-script: `tools/watch_device.py` kijkt mee op de broker met het beheeraccount uit `.env` (een eigen client-id, dus de backend blijft verbonden). Geef als agent altijd `--seconds`, want `timeout` werkt niet in je shell.

```bash
backend/.venv/bin/python tools/watch_device.py watch firebeetle --seconds 10            # log, status, info, ack, mode
backend/.venv/bin/python tools/watch_device.py watch firebeetle --telemetry --seconds 10
backend/.venv/bin/python tools/watch_device.py watch firebeetle --until "🔊" --seconds 30  # exit 0 = gezien, 1 = niet
backend/.venv/bin/python tools/watch_device.py mode firebeetle low_energy               # retained
backend/.venv/bin/python tools/watch_device.py cmd firebeetle play_phrase --args '{"phrase": "connected_low_energy"}'
```

Retained berichten (`status`, `info`, `mode`) komen meteen binnen met `(retained)`. `mode` en `cmd` omzeilen de backend: de database kent de mode niet (de backend publiceert bij zijn volgende start of wijziging weer zijn eigen waarde) en het commando wordt niet opgeslagen. Gebruik ze alleen op het dev-bord, en zet daarna de mode terug. Wil je dat het commando in de app zichtbaar is, gebruik dan de API (`POST /api/v1/devices/<id>/commands`).

## Modules

Elke module in `firmware/src/` doet één taak en blokkeert nooit; `main.cpp` roept ze aan vanuit `loop()`. De lijst staat bovenaan `main.cpp` en in `docs/onderdelen/firmware.md`. Nieuwe hardware (een sensor, een relais) krijgt een eigen module met `begin()` en een `maintain()` of `update()` die op `millis()` werkt.

- Berichten bouwen en lezen gebeurt alleen in `lib/contract/` (zonder Arduino-code, native getest). Een wijziging in het contract: skill `device-koppeling`.
- `mqtt_link` draait esp-mqtt in een eigen FreeRTOS-taak. Callbacks van esp-mqtt (en van NimBLE) kopiëren alleen gegevens en zetten ze in een wachtrij; het werk gebeurt in `loop()`. Roep vanuit zo'n callback nooit code aan die op de hoofdtaak rekent.
- `publish()` is veilig vanuit elke taak.

## Geheugen en TLS

- Budget: TLS kost tijdens het verbinden 40–50 KB heap, NimBLE ongeveer 60 KB. Houd na het verbinden minstens 50 KB vrij (`heap` in de telemetrie, `appcreator dev` toont het).
- Bord: DFRobot FireBeetle 2 ESP32-S3-U (N16R8: 16 MB flash, 8 MB octale PSRAM, `qio_opi`), eigen USB van de chip (`ARDUINO_USB_CDC_ON_BOOT=1`).
- Flash: `pio run` toont het gebruik. De partitie-indeling is `firmware/partitions_16MB.csv` (twee app-partities van 6 MB voor OTA, ~3,9 MB LittleFS met label `spiffs`, 64 KB coredump). Boven 85 % eerst kijken wat er zo groot is, niet een andere indeling kiezen zonder overleg: een andere indeling kan alleen via USB en wist OTA- en LittleFS-data (NVS blijft op `0x9000`).
- USB-ontvangstbuffer: de USB CDC van de S3 bewaart standaard 256 bytes; `main.cpp` zet hem op 1024 (`Serial.setRxBufferSize` vóór `Serial.begin`). Wordt een bericht via USB langer (instellen), vergroot dan ook die buffer en de regelbuffer van `serial_console`.
- TLS controleert de broker tegen de Let's Encrypt-roots in `include/certs.h` (geldig tot 2035 en 2040). Een eigen certificaat of een andere CA hoort daar ook bij.

## Instellingen en wachtwoorden

Wifi, broker en het account van het apparaat staan **niet** in de broncode maar in NVS (`config_store`). Ze komen erin via `tools/provision_device.py` (USB) of BLE. Zet dus geen `secrets.h` met wachtwoorden in de firmware. Testgegevens voor een ontwikkelbord stel je in met het instelscript, niet in code.

## Periodiek werk

Gebruik hetzelfde patroon als de telemetrie in `firmware/src/main.cpp`: onthoud het tijdstip van de laatste uitvoering en vergelijk met `millis()`. Het verschil `millis() - vorige` blijft kloppen als `millis()` na ongeveer 49 dagen overloopt.

## Problemen opsporen

- **Herstart in een lus:** lees de reden in de seriële monitor. `Guru Meditation` wijst op een ongeldige pointer of een te kleine stack; een watchdog-reset op code die te lang blokkeert.
- **Crash na uren:** log `ESP.getFreeHeap()`. Een dalende waarde wijst op een geheugenlek of fragmentatie.
- **Upload mislukt:** controleer de kabel (een laadkabel geeft geen data) en de poort met `pio device list`. Pakt PlatformIO `/dev/cu.Bluetooth-Incoming-Port`, dan ziet de Mac het bord niet: andere kabel, BOOT ingedrukt houden en RST, daarna `--port /dev/cu.usbmodem…`.
- **OTA: "Host … Not Found" of "No route to host":** macOS geeft het programma geen toegang tot het lokale netwerk. Systeeminstellingen → Privacy en beveiliging → Lokaal netwerk → zet VS Code/Terminal aan en herstart het.
- **Opstartreden `unknown`** na flashen of een USB-reset is normaal (de USB-reset heeft in IDF 4.4 geen eigen code).
- **Verbindt niet met de broker:** lees `[esp32]` in `appcreator dev`. `MQTT fout` direct na wifi wijst op een verkeerd adres of wachtwoord (opnieuw instellen; ook na "Nieuw wachtwoord" in de app). `MQTT-client niet aangemaakt` wijst op een configconflict van esp-mqtt (bijv. een CA-certificaat bij `mqtt://`); bij `wss://` op TLS (klopt het domein, is de klok van de server goed?). In `env:dev` zoekt de firmware na 20 seconden zelf via mDNS.
- **Led knippert snel:** het apparaat is niet ingesteld. Fabrieksinstellingen: `{"factory_reset":true}` via de seriële monitor.
