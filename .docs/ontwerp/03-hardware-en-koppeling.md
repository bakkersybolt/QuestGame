# Hardware en koppeling

De basis (firmware, broker, contract, instellen via USB) staat in `docs/onderdelen/koppeling.md`. Hier staat wat deze app er bovenop nodig heeft.

## Uitgangspunt: stand-alone

De controller werkt **stand-alone, zonder wifi**. Buiten logt hij alles in zijn eigen flashgeheugen. Zodra hij weer wifi-bereik heeft, synchroniseert hij het log met de backend.

## Hardware-stack

Dit is de basisopzet. De exacte typen zijn nog niet gekozen; zie de todo `.todos/firmware/hardware-onderdelen-kiezen.md`. Tot die keuze er is, worden de plakken gebouwd met de simulator.

| Onderdeel | Keuze (voorlopig) | Aansluiting | Waarvoor |
| :--- | :--- | :--- | :--- |
| Microcontroller | ESP32-S3-ontwikkelbord met PSRAM (bijv. Seeed XIAO ESP32S3 Sense of ESP32-S3-DevKitC) | | Genoeg geheugen om te bufferen; kan later een camera aan |
| Bewegingssensor (IMU) | MPU-6050 of LSM6DS3 | I2C | Rennen, lopen en stilstaan herkennen |
| Licht/UV | LTR390 of BH1750 | I2C | Buiten-score |
| GPS | u-blox NEO-M8N of NEO-6M | UART | Aantal satellieten voor de buiten-score; later ook de grens en "ren van A naar B" |
| Temperatuur/vocht | BME280 of SHT31 | I2C | Buiten-score, vergeleken met het echte weer |
| Wifi-signaal thuis | ingebouwd (RSSI) | | Buiten-score |
| Led | ingebouwd of RGB | GPIO | Status (quest bezig, klaar, geheugen vol) |
| Knop | nog open, zie `.docs/open-vragen/knop-op-controller.md` | GPIO | Rondje zelf starten en stoppen |

- **Voeding:** een LiPo-batterij met laadcircuit. De controller slaapt buiten niet diep, want hij meet continu beweging. Het doel is 1 à 2 uur speeltijd.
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

### Wat het apparaat zelf beslist

- **Op de controller:** de activiteit per seconde (stil, lopen of rennen) uit de IMU-data, met drempels die met `record_raw` zijn afgesteld. Ruwe IMU-data wordt buiten niet bewaard: twee uur aan ruwe meetwaarden past niet goed in het geheugen en is traag om te versturen.
- **In de backend:** of de speler binnen of buiten was (de buiten-score uit licht, satellieten, temperatuur en vocht vergeleken met het weer, en het wifi-signaal), de renstukken en of de quest is gehaald. Zo kan de formule veranderen zonder opnieuw te flashen.

## Zonder verbinding

- De controller logt stand-alone naar zijn flashgeheugen, zonder verbinding met de backend.
- **Geheugen vol** (na ongeveer 8 uur log): hij stopt met opslaan en knippert de led oranje. Hij overschrijft niets.
- **Batterij onder 10%:** hij sluit het log netjes af, zodat er niets verloren gaat.
- Er zijn geen actuatoren die iets gevaarlijks kunnen doen (alleen de led). Een veilige stand is niet nodig.

## Updates

Via USB (`appcreator flash`). OTA valt buiten de PoC.

## Fouten en veiligheid

- **Een stuk log komt dubbel binnen:** de backend herkent het aan rondje-id plus volgnummer en slaat het één keer op.
- **`start_quest` komt dubbel binnen:** de controller herkent het commando-id en voert het niet nog eens uit.
- **Een stuk log komt niet aan:** de controller wist alleen bevestigde stukken en stuurt de rest bij de volgende verbinding opnieuw.

## Contractwijzigingen

De precieze vorm (topic, velden) bepaalt de skill `device-koppeling` per plak. Het plaknummer volgt uit de bouwvolgorde (ronde 9).

| Wijziging | Soort | Plak |
| :--- | :--- | :--- |
| Stuk van een rondje-log (`session_id`, `seq`, regels met tijdstempel, `activity` en buiten-signalen) | nieuw bericht/topic, apparaat naar backend | volgt |
| Bevestiging van een logstuk door de backend | bericht, backend naar apparaat | volgt |
| `battery_pct` in de telemetrie | meting | volgt |
| `start_quest` | commando | volgt |
| `record_raw` met ruwe IMU-data | commando + bericht | volgt |
| `storage_full`, `sensor_unavailable` | foutcodes | volgt |
