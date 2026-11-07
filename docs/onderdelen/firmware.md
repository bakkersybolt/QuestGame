---
onderwerp: Firmware
categorie: onderdeel
trefwoorden: [firmware, kop, stem, mode, esp32, esp32-s3, firebeetle, platformio, flashen, usb, nvs, mdns, led, ota, rollback, live, ntp, partitie, opstartreden, sensor, onderdelen, pinnen, i2c, i2s, keypad, led-ring, speaker, microfoon, sd, kompas, compass, gyroscoop, kalibreren, uitlijnen, logboek, log_chunk, littlefs, signal, storage_full, activiteit]
code:
  - firmware/
bijgewerkt: sprint-6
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
| `mqtt_link` | Broker (esp-mqtt): last will, TLS, wachtrij voor commando's, `info` met IP en opstartreden; leest de retained topics `mode` en `compass` en geeft ze in de hoofdlus aan een callback (`main.cpp` geeft `mode` aan `head` en `voice`, `compass` aan `compass`); zet `log_chunk_ack` in een eigen wachtrij voor `log_sync` |
| `broker_discovery` | Alleen `env:dev`: broker zoeken via mDNS als het opgeslagen adres niet werkt |
| `commands` | Commando uitvoeren (`blink`, `ping`, `live`, `test_led_ring`, `test_speaker`, `test_gps`, `diag`, `play_phrase`, `calibrate_compass`, `align_ring`, `signal`) en een ack sturen; `live` tijdens een update krijgt de fout `busy`; `play_phrase` zonder WAV `not_found`; `signal` met een onbekend patroon of kleur `invalid_args`. De laatste 8 commando-id's worden onthouden: hetzelfde id nog eens krijgt alleen de eerdere ack |
| `live_stream` | Live metingen op `live` (1–10 Hz, hooguit 300 s); stopt vanzelf, pauzeert tijdens OTA. Hooguit `LIVE_MAX_ITEMS` (20) metingen in `LIVE_PAYLOAD_SIZE` (768) bytes (`lib/contract/messages.h`, native getest); past iets niet, dan één waarschuwing in de log |
| `time_sync` | Klok via NTP (`pool.ntp.org`, Nederlandse tijd) |
| `ota_link` | Bijwerken via wifi (ArduinoOTA) en de enige plek die mDNS start |
| `boot_guard` | Rollback na een mislukte update; opstartreden (een reset via USB wordt `unknown`, de resetknop `power_on`) |
| `remote_log` | Logs naar USB en naar `devices/<id>/log`; `LOGC_INFO(contract::COMPONENT_GPS, …)` geeft de regel een onderdeel mee |
| `diag` | Diagnose per onderdeel (`diag`, GPS en microfoon, hooguit 600 s): elke seconde een bericht op `diag`. Voor de GPS leest `sensors` dan ook de NMEA-zinnen, niet-blokkerend, en stuurt ze alleen na `lib/nmea` |
| `status_led` | Led: snel = niet ingesteld, langzaam = verbinden, korte puls = verbonden, dubbel = bijwerken |
| `pins.h` | Pinnen en I2C-adressen, overgenomen uit `.docs/hardware/design-docs/aansluitschema.md`; ook de assen van het kompas (`MAG_AXES`) en de richting van de ring (`RING_CLOCKWISE`) |
| `components` | Status per onderdeel; retained op `components` na elke verbinding en na een verandering (hooguit 1× per s) |
| `sensors` | I2C bus A (1/2): IMU met stappenteller, kompas, SHT41, GPS (alleen satellieten), camera-controle; bus B (43/44): MAX17048. Zoekt ontbrekende onderdelen elke 10 s opnieuw. Versnelling, gyroscoop en kompas elke 25 ms (~40 Hz) naar `compass` (de leestijd staat ~50 s na het opstarten één keer in de log: "Beweging: …") |
| `inputs` | Duimknop (GPIO 3) en keypad (ladder op ADC 10; staat uit tot `KEYPAD_ENABLED=1` in `platformio.ini`); een druk gaat direct als telemetrie mee (hooguit 4× per s) |
| `audio` | Microfoon (PDM, I2S0) als geluidsniveau `mic_db`: probeert bij het starten beide draadvolgordes en beide kanalen, en elke 30 s opnieuw zolang hij stil is; speaker (I2S1) met testtoon (hooguit 3 s, zacht), piep en `writeSpeaker` voor de stem (DMA-buffer ± 256 ms); geen nieuwe microfoonproef terwijl de speaker speelt |
| `led_ring` | SK6812-ring (GPIO 18), hooguit 20 % helderheid. Voorrang: tests (`test_led_ring`, `test_gps`) > kalibreren > uitlijnen > `signal` (4× 200/200 ms in de kleur van de wachter: vuur rood, wind lavendel, ijs lichtblauw, water diepblauw) > log vol (elke 4 s 300 ms oranje) > `unlinked` > kompas > kop. Een `signal` tijdens kalibreren of uitlijnen wordt niet getoond (wel ge-ackt) |
| `flash_fs` | Mount LittleFS één keer, lezen en schrijven, voor de stem en het log; formatteert nooit |
| `log_store` | Continu log zolang hij aanstaat: elke seconde activiteit en stappen, elke 10 s de signalen (satellieten, thuis-wifi, temperatuur, vocht, batterij, `target_distance_m` alleen in kompasstand `target` met fix; nooit een positie). Een minuut = één stuk. Zie [Logboek](logboek.md) en "Log op flash" hieronder |
| `log_sync` | Stuurt de stukken pas na NTP op `log_chunk` (QoS 1): hooguit 4 onbevestigd, na 30 s zonder `log_chunk_ack` opnieuw, na herverbinden vanaf het oudste onbevestigde stuk |
| `head` | De kop volgt `mode`: `unlinked` knippert rood (1,1 s), `low_energy` rustig grijs met afwisselend bleek goud, `connected` zacht wit. Bewaard in NVS (sleutel `mode`), zonder waarde `unlinked`. Patroon en "welke zin bij welke wisseling" in `head.h` (native getest) |
| `compass` | De ring als kompasnaald (stand `off`/`north`/`target`), kalibreren en ring uitlijnen; bewaart bericht, kalibratie en uitlijning in NVS (`compass`, `compass_cal`, `ring_align`); meldt `target_distance_m`/`target_bearing_deg` en de diagnose in de live-stream. De GPS-positie blijft in het geheugen. Zie [Kompas](kompas.md) |
| `voice` | Speelt `/phrases/<sleutel>.wav` uit LittleFS in stukjes af; bij opstart in `unlinked` en bij een echte wisseling van `mode`. Zie [Stem](stem.md) |
| `gps_test` | Satelliettest voor buiten (`test_gps`, 1–60 min, ook zonder wifi): led 1 rood, een groene led per satelliet (hooguit 7, 40 % helderheid), knippert rood zonder GPS; stopt na de tijd of met de duimknop. Geen camera-controle tijdens de test (de klok stoort de GPS). Uitslag in `detail` van `gps`; patroon en tekst in `lib/gps_test` (native getest) |
| `storage` | microSD (SPI): alleen of er een kaart is; zonder kaart elke 30 s opnieuw |
| `lib/contract`, `lib/provisioning`, `lib/inputs`, `lib/gps_test` | Berichten, instellen en het keypad lezen, zonder Arduino-code (native getest) |
| `lib/compass` | Kalibratie, koers met kantelcorrectie, gyrofilter, afstand en peiling, ringpatronen; native getest in `test/test_compass` |
| `lib/activity` | Voorlopige regel per seconde uit het stappentempo over 3 s: ≥ 2,5/s `r`, ≥ 0,8/s `w`, anders `s`, zonder stappenteller `-`; native getest in `test/test_activity` (sprint 7 vervangt de regel) |
| `lib/log_format` | Een stuk opbouwen, als vast record (220 B met CRC) op flash, de index, en als `log_chunk` via het contract; native getest tegen `backend/tests/fixtures/log_chunks/afternoon.json` |
| `lib/wav` | Controleert de WAV-header (mono 16 kHz 16 bit) en maakt stereo met volume; native getest in `test/test_wav` |
| `lib/nmea` | Haalt breedte, lengte, hoogte, snelheid en koers uit de NMEA-zinnen en gooit onbekende zinnen weg (privacy); native getest in `test/test_nmea` |

## Bouwen en flashen

| Wat | Commando |
| :--- | :--- |
| Compileren | `cd firmware && pio run` (standaard `dev`; `-e prod` voor productie) |
| Flashen via USB | `appcreator flash` in de projectroot (`--env prod`, `--port /dev/cu.usbmodem…`) |
| Bijwerken via wifi | `cd firmware && pio run -e ota -t upload` of `appcreator flash --env ota` |
| Zinnen (WAV's) via wifi | `cd firmware && pio run -e ota -t uploadfs` (via USB: `-e dev`); wist heel LittleFS, ook het log: alleen na "Log: alles bevestigd" |
| Tests op de laptop | `cd firmware && pio test -e native` |
| Instellen | `backend/.venv/bin/python tools/provision_device.py --name "<naam>"` |

`appcreator dev` (niet `./dev.sh`) toont de USB-uitvoer als `[esp32]` en laat de poort los tijdens flashen en instellen. Problemen met flashen of OTA: [Beheer](../beheer.md#problemen).

## OTA en rollback

`env:ota` bouwt hetzelfde als `dev` en uploadt met espota. `scripts/ota_env.py` leest `OTA_HOST` (bijv. `<device_id>.local`) en `OTA_PASSWORD` uit de `.env` in de projectroot; een shellvariabele gaat voor, `--upload-port` gaat voor `OTA_HOST`. Het wachtwoord komt op de controller via `provision_device.py`; zonder wachtwoord staat OTA uit.

Een nieuwe versie is pas goedgekeurd als MQTT verbonden is. Lukt dat niet binnen 120 s met wifi, of herstart hij tijdens die controle, dan start de vorige versie weer en meldt `info` `reset_reason: ota_rollback`. Testen kan met een build met `-D BOOT_GUARD_SELFTEST_FAIL=1`.

## Onderdelen

Elk onderdeel meldt `ok`, `missing`, `error`, `unchecked` of `disabled` (uitgezet met een bouwvlag) met een toelichting. Een stille microfoon meldt per proef wat hij zag, bijv. `47/11 L=0 R=0` (`=`: de lijn blijft op die waarde, `~`: spreiding). Uitvoer (speaker, led-ring) en knoppen kunnen zichzelf niet controleren: die staan op `unchecked` tot een test of een druk. De camera wordt alleen aangesproken (XCLK kort aan, product-id lezen); een foto maken komt later. De bibliotheken staan op een vaste versie in `platformio.ini`.

## Log op flash

| Bestand | Inhoud |
| :--- | :--- |
| `/log/<sessie>_<n>.bin` | Stukken `n*60` tot `n*60+59` van een sessie, elk een record van 220 B |
| `/log/index.bin` | Per sessie de opstarttijd en tot welk `seq` alles bevestigd is (via `index.tmp`) |
| Opruimen | Een bestand gaat weg zodra al zijn stukken bevestigd zijn |
| Ruimte | ~16 KB per uur: de ~3,7 MB naast de stem is ruim 200 uur |
| Vol | Onder 64 KB vrij of bij 24 wachtende sessies: loggen stopt, `storage` wordt `error` "storage_full: …", logregel, ring knippert oranje |
| Thuis-wifi | Verbonden: de sterkte (`wifi_rssi`); "netwerk niet gevonden" in de laatste 90 s: `null` (niet zichtbaar); anders weggelaten (niet gemeten) |
| Batterij | Onder 10 %: lopend stuk meteen weggeschreven; onder 5 %: loggen stopt (tot 8 %) |

## Beheer en valkuilen

- Het platform staat vast in `platformio.ini` (`espressif32 @ 7.1.3`, Arduino 2.x). Overstappen doe je bewust (skill `esp32-development`).
- Partities: `partitions_16MB.csv`, twee app-partities van 6 MB (OTA met rollback), ~3,9 MB LittleFS en 64 KB coredump. NVS staat op de standaardplek.
- Tijdens het ontvangen van een update staat `loop()` stil; commando's wachten zolang.
- Fabrieksinstellingen: stuur `{"factory_reset":true}` via de seriële monitor.

## Zie ook

- [Koppeling met de hardware](koppeling.md)
- [Stem van de communicator](stem.md)
- [Kompas op de led-ring](kompas.md)
