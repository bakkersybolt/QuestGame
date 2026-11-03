# Hardware en koppeling

De basis (firmware, broker, contract, instellen via USB) staat in `docs/onderdelen/koppeling.md`. Hier staat wat deze app er bovenop nodig heeft.

## Uitgangspunt: stand-alone

De controller werkt **stand-alone, zonder wifi**. Buiten logt hij alles in zijn eigen flashgeheugen. Zodra hij weer wifi-bereik heeft, synchroniseert hij het log met de backend.

## Hardware-stack

De onderdelen zijn gekozen; de bron met aansluitingen, stroom, maten en prijzen is `.docs/hardware/design-docs/componenten.md`. Deze tabel vat samen wat de koppeling ervan merkt. De firmware draait sinds sprint 4 op de FireBeetle; de sensoren komen in sprint 7, tot dan werken die plakken met de simulator.

| Onderdeel | Keuze | Aansluiting | Waarvoor |
| :--- | :--- | :--- | :--- |
| Microcontroller | DFRobot FireBeetle 2 ESP32-S3-U, N16R8 (16 MB flash, 8 MB PSRAM); bord `dfrobot_firebeetle2_esp32s3` in `firmware/platformio.ini` | | Genoeg geheugen om te bufferen en voor OTA met rollback; camera via FPC |
| Beweging + kompas | Adafruit LSM6DS3TR-C + LIS3MDL, met stappenteller | I2C | Rennen, lopen en stilstaan herkennen |
| Licht | De camera (OV2640) als lichtmeter | DVP + SCCB | Buiten-score |
| GPS | DFRobot Gravity GNSS L76K | I2C | Aantal satellieten voor de buiten-score; later ook de grens en "ren van A naar B" |
| Temperatuur/vocht | Adafruit SHT41 | I2C | Buiten-score, vergeleken met het echte weer |
| Batterijmeter | Adafruit MAX17048 | I2C | `battery_pct` |
| Wifi-signaal thuis | ingebouwd (RSSI) | | Buiten-score |
| Led | ingebouwde led (pin 21) voor de status; later een SK6812-ring | GPIO | Status (verbonden, bijwerken, quest bezig, geheugen vol) |
| Knop | duimknop (zie ook `.docs/open-vragen/knop-op-controller.md`) | GPIO | Rondje zelf starten en stoppen |

- **Voeding:** een 18650-cel (XTAR 3500 mAh), geladen via USB-C op de FireBeetle. De controller slaapt buiten niet diep, want hij meet continu beweging. Het doel is 1 à 2 uur speeltijd.
- **Plek:** draagbaar, buiten in het speelveld. Thuis is er wifi-bereik.

## Koppeling

- **Aantal en plek:** één controller. Thuis verbindt hij via wifi met de broker: lokaal tijdens het ontwikkelen, in productie via `wss://aaronbakker.nl/mqtt`.
- **Verbinding:** wifi met MQTT, alleen op de thuis-wifi waarmee de controller is ingesteld.
- **Instellen:** via USB met `tools/provision_device.py`, door de beheerder.
- **Besluit BLE:** nee. Er is één beheerder die instelt, en USB volstaat.

## Functies

### Een rondje buiten

1. De controller ontvangt de quest thuis als commando `start_quest` en bevestigt dat met een ack.
2. Een rondje begint als de thuis-wifi wegvalt. Vanaf dat moment schrijft de controller het log naar zijn flashgeheugen.
3. Het rondje eindigt als de controller weer verbinding heeft.
4. Daarna stuurt hij het log in genummerde stukken naar de backend. De backend bevestigt elk stuk, en pas daarna wist de controller het. Valt de verbinding halverwege weg, dan gaat de volgende keer verder waar het gebleven was.
5. De backend berekent de buiten-tijd en de renstukken, en beoordeelt de quest.

Is er bij vertrek geen quest ontvangen, dan logt de controller toch. Het rondje telt dan als "vrij buiten spelen", en de backend koppelt het aan de quest die openstaat.

### Wat er in het log komt

| Meting | Sleutel (voorlopig) | Eenheid | Hoe vaak |
| :--- | :--- | :--- | :--- |
| Activiteit (beslist op de controller) | `activity` | `still` / `walk` / `run` | 1× per seconde (IMU gemeten op 50 Hz) |
| Licht / UV | `lux`, `uv_index` | lux, index | elke 10 s |
| GPS-satellieten | `gps_sats` | aantal | elke 10 s |
| Temperatuur | `temp_c` | °C | elke 10 s |
| Vochtigheid | `humidity` | % | elke 10 s |
| Wifi-signaal thuis | `wifi_rssi` | dBm (leeg als het netwerk niet zichtbaar is) | elke 10 s |
| Batterij | `battery_pct` | % | elke 60 s, en ook in de gewone telemetrie |

Elke regel heeft een tijdstempel. De controller haalt de tijd thuis op via NTP; buiten loopt zijn eigen klok door.

### Commando's

| Commando | Argumenten (grenzen) | Wat het apparaat doet | Bevestiging |
| :--- | :--- | :--- | :--- |
| `start_quest` | `quest_id` (string); verdere velden volgen uit de questcatalogus | Bewaart de quest en zet de led op "quest bezig" | ack direct |
| `record_raw` | `seconds`: 10–60, standaard 30 | Kalibratiemodus: neemt ruwe IMU-data op en stuurt die direct door, om de drempels voor rennen af te stellen | ack direct, data na afloop |

Voor beheer en ontwikkeling (sprint 4):

| Commando | Argumenten (grenzen) | Wat het apparaat doet | Bevestiging |
| :--- | :--- | :--- | :--- |
| `blink` | `times`: 1–20 | Laat de led knipperen | ack direct |
| `ping` | geen | Niets; de backend meet de vertraging (`latency_ms` = ack − verzonden) | ack direct |
| `live` | `seconds`: 0–300, standaard 60 (`0` stopt); `rate_hz`: 1–10, standaard 5 | Stuurt heap, PSRAM, RSSI en chiptemperatuur op het topic `live` (QoS 0, niet retained, niet opgeslagen); stopt vanzelf, en bij verlies van de broker | ack direct; `busy` tijdens een OTA-update |

| Topic | Richting | Wat |
| :--- | :--- | :--- |
| `telemetry` | apparaat → backend | Metingen elke 10 s, opgeslagen |
| `live` | apparaat → backend | Live metingen tijdens `live`, alleen doorgegeven aan de app |
| `status`, `info` | apparaat → backend (retained) | Online/offline; firmware, bord, IP en de reden van de laatste opstart (`reset_reason`, ook `ota_rollback`) |
| `log`, `ack` | apparaat → backend | Logregels en bevestigingen van commando's |
| `cmd` | backend → apparaat | Commando's |

### Wat het apparaat zelf beslist

- **Op de controller:** de activiteit per seconde (stil, lopen of rennen) uit de IMU-data, met drempels die met `record_raw` zijn afgesteld. Ruwe IMU-data wordt buiten niet bewaard: twee uur aan ruwe meetwaarden past niet goed in het geheugen en is traag om te versturen.
- **In de backend:** of de speler binnen of buiten was (de buiten-score uit licht, satellieten, temperatuur en vocht vergeleken met het weer, en het wifi-signaal), de renstukken en of de quest is gehaald. Zo kan de formule veranderen zonder opnieuw te flashen.

## Zonder verbinding

- De controller logt stand-alone naar zijn flashgeheugen, zonder verbinding met de backend.
- **Geheugen vol** (na ongeveer 8 uur log): hij stopt met opslaan en knippert de led oranje. Hij overschrijft niets.
- **Batterij onder 10%:** hij sluit het log netjes af, zodat er niets verloren gaat.
- Er zijn geen actuatoren die iets gevaarlijks kunnen doen (alleen de led). Een veilige stand is niet nodig.

## Updates

- **Via USB:** `appcreator flash`, de eerste keer en na een nieuwe flash-indeling.
- **Via wifi (OTA):** met PlatformIO en ArduinoOTA in het thuisnetwerk (`appcreator flash --env ota` of `pio run -e ota -t upload`), beveiligd met `OTA_PASSWORD`. Er is één update-route; bijwerken via de backend of de app is een open vraag (`.docs/open-vragen/ota-via-backend.md`).
- **Rollback:** de flash heeft twee app-partities. Een nieuwe versie is pas goedgekeurd als de controller met de broker verbonden is. Lukt dat niet binnen 120 s met wifi, dan start de vorige versie weer en meldt `info` `reset_reason: ota_rollback`; de app toont dat op #9 Apparaten.
- Hoe het werkt en hoe je het doet: `docs/onderdelen/firmware.md` en `docs/beheer.md`.

## Fouten en veiligheid

- **Een stuk log komt dubbel binnen:** de backend herkent het aan rondje-id plus volgnummer en slaat het één keer op.
- **`start_quest` komt dubbel binnen:** de controller herkent het commando-id en voert het niet nog eens uit.
- **Een stuk log komt niet aan:** de controller wist alleen bevestigde stukken en stuurt de rest bij de volgende verbinding opnieuw.

## Contractwijzigingen

De precieze vorm (topic, velden) bepaalt de skill `device-koppeling` per plak. Het plaknummer volgt uit de bouwvolgorde (ronde 9).

| Wijziging | Soort | Plak |
| :--- | :--- | :--- |
| `ping`, `live` en het topic `live`; foutcode `busy` | commando's + topic | 11 (gebouwd, sprint 4) |
| `psram_free` in de telemetrie; `ip` en `reset_reason` in `info` | meting + velden | 10 en 12 (gebouwd, sprint 4) |
| Stuk van een rondje-log (`session_id`, `seq`, regels met tijdstempel, `activity` en buiten-signalen) | nieuw bericht/topic, apparaat naar backend | volgt |
| Bevestiging van een logstuk door de backend | bericht, backend naar apparaat | volgt |
| Topic `components` (stand per onderdeel); sensorsleutels in de telemetrie (`temp_c`, `humidity`, `battery_pct`, `battery_v`, `gps_sats`, `steps`, `accel_g`, `heading_deg`, `mic_db`, `keypad_key`, `keypad_mv`, `button_pressed`); `test_led_ring`, `test_speaker`; `sensor_unavailable` | topic + metingen + commando's | 22 (gebouwd, 2026-11-03) |
| `battery_pct` in het log van een rondje | meting | volgt |
| `start_quest` | commando | volgt |
| `record_raw` met ruwe IMU-data | commando + bericht | volgt |
| `storage_full` | foutcode | volgt |
