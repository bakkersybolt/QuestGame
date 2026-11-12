# Hardware en koppeling

De basis (firmware, broker, contract, instellen via USB) staat in `docs/onderdelen/koppeling.md`. Hier staat wat deze app er bovenop nodig heeft.

## Uitgangspunt: stand-alone

De controller (in het verhaal: de communicator) werkt **stand-alone, zonder wifi**. Hij **logt continu** zolang hij aanstaat, binnen en buiten, in zijn eigen flashgeheugen. Zodra hij wifi-bereik heeft, synchroniseert hij het nieuwe deel van het log met de backend. De backend bepaalt achteraf wanneer de speler buiten was (besluit 2026-11-07, na het onboardingbesluit).

## Hardware-stack

De onderdelen zijn gekozen; de bron met aansluitingen, stroom, maten en prijzen is `.docs/hardware/design-docs/componenten.md`. Deze tabel vat samen wat de koppeling ervan merkt. De firmware draait sinds sprint 4 op de FireBeetle; de sensoren komen in sprint 7, tot dan werken die plakken met de simulator.

| Onderdeel | Keuze | Aansluiting | Waarvoor |
| :--- | :--- | :--- | :--- |
| Microcontroller | DFRobot FireBeetle 2 ESP32-S3-U, N16R8 (16 MB flash, 8 MB PSRAM); bord `dfrobot_firebeetle2_esp32s3` in `firmware/platformio.ini` | | Genoeg geheugen om te bufferen en voor OTA met rollback; camera via FPC |
| Beweging + kompas | Adafruit LSM6DS3TR-C + LIS3MDL, met stappenteller | I2C | Rennen, lopen en stilstaan herkennen |
| Licht | De camera (OV2640) als lichtmeter | DVP + SCCB | Later een extra term in de buiten-score (`brightness`, todo `camera-driver`); sinds sprint 6 telt licht niet mee |
| GPS | DFRobot Gravity GNSS L76K | I2C | Aantal satellieten voor de buiten-score; later ook de grens en "ren van A naar B" |
| Temperatuur/vocht | Adafruit SHT41 | I2C | Buiten-score, vergeleken met het echte weer |
| Batterijmeter | Adafruit MAX17048 | I2C | `battery_pct` |
| Wifi-signaal thuis | ingebouwd (RSSI) | | Buiten-score |
| Led | SK6812-ring in de kop (en de ingebouwde led, pin 21, voor ontwikkelen) | GPIO | De kop vertelt het verhaal: niet gekoppeld (rood), energie laag (grijs met goud), contact (lavendel); ook bijwerken en geheugen vol. Werkt ook als kompasnaald (sprint 5b) |
| Speaker | MAX98357 (I2S) met een speaker van 8 Ω | I2S | De computerstem: vaste zinnen als WAV in LittleFS |
| Knop | duimknop (zie ook `.docs/open-vragen/knop-op-controller.md`) | GPIO | Nog geen functie in de PoC; vrij voor later (bijv. een bericht opnieuw afspelen). Een rondje start niet met de knop |

- **Voeding:** een 18650-cel (XTAR 3500 mAh), geladen via USB-C op de FireBeetle. De controller slaapt buiten niet diep, want hij meet continu beweging. Het doel is 1 à 2 uur speeltijd.
- **Plek:** draagbaar, buiten in het speelveld. Thuis is er wifi-bereik.

## Koppeling

- **Aantal en plek:** één controller. Thuis verbindt hij via wifi met de broker: lokaal tijdens het ontwikkelen, in productie via `wss://aaronbakker.nl/mqtt`.
- **Verbinding:** wifi met MQTT, alleen op de thuis-wifi waarmee de controller is ingesteld.
- **Instellen:** via USB met `tools/provision_device.py`, door de beheerder.
- **Besluit BLE:** nee. Er is één beheerder die instelt, en USB volstaat.

## Functies

### Continu loggen en buiten-periodes

1. Zolang de communicator aanstaat, schrijft hij het log naar zijn flashgeheugen: binnen en buiten, met of zonder wifi. Er is geen start- of stopmoment.
2. Heeft hij wifi, dan stuurt hij het nieuwe deel van het log in genummerde stukken naar de backend. De backend bevestigt elk stuk, en pas daarna wist de communicator het. Valt de verbinding halverwege weg, dan gaat de volgende keer verder waar het gebleven was.
3. De backend knipt uit het log de **buiten-periodes** (rondjes; met de buiten-score uit GPS-satellieten, het wifi-signaal van thuis, en temperatuur en vocht tegenover het weer van Open-Meteo) en telt daarin de **renstukken en stappen**. Hoe de score en het knippen werken: `docs/onderdelen/rondjes.md`.
4. De backend beoordeelt daarmee de open opdracht en verhoogt de communicatie-energie (zie `02-gebruikers-en-stromen.md`, stroom C).

De communicator kent de opdracht niet: die bestaat alleen in de backend. Het commando `start_quest` uit het eerdere ontwerp vervalt daarmee.

### De kop en de stem

De backend bepaalt in welke toestand de communicator staat en publiceert die **retained** op het topic `mode`. De communicator bewaart de laatste toestand in NVS, zodat de kop ook na aanzetten zonder wifi meteen klopt. Zonder bewaarde toestand geldt `unlinked`.

| Toestand (`mode`) | Kop | Stem |
| :--- | :--- | :--- |
| `unlinked` | Knippert rood | Bij aanzetten en bij het wisselen naar deze toestand: "Niet verbonden. Log in." |
| `low_energy` | Rustig grijs met een zwak gouden randje (voorstel uit de mockup) | Bij het wisselen: "Verbonden. Energie laag." |
| `connected` | Rustig in de kleur van het maatje (later) | volgt |

Een **eenmalige gebeurtenis** zoals het eerste contact (de kop flitst een paar keer lavendel) gaat als commando, niet als toestand.

- **Stem:** vaste zinnen als WAV (mono, 16 kHz, 16 bit; ± 32 kB per seconde) in LittleFS (± 3,9 MB). De zinnen worden één keer op de laptop gemaakt (tekst-naar-spraak, robotachtig bewerkt) en met een upload van het bestandssysteem op de communicator gezet (USB of OTA). De lijst zinnen staat in het contract; een ontbrekend bestand geeft een korte piep en een logregel.
- **Volume:** vast in de PoC.

### Het kompas op de ring (sprint 5b)

De led-ring werkt als kompasnaald. De backend publiceert de stand **retained** op het topic `compass` (QoS 1); de communicator bewaart het laatste bericht in NVS, zodat de ring buiten zonder wifi blijft wijzen.

| Bericht | Ring |
| :--- | :--- |
| `{"v":1,"mode":"off"}` | Geen kompas: de kop |
| `{"v":1,"mode":"north"}` | IJsblauw licht naar het geografische noorden; zonder koers zwak rondlopend ijsblauw |
| `{"v":1,"mode":"target","lat_e6":…,"lon_e6":…,"radius_m":10}` | Goud licht naar het doel; binnen `radius_m` (5–30) pulseert de hele ring groen; zonder GPS-fix zwak rondlopend goud |

- **Wie bepaalt het doel:** de backend rekent `devices.compass_mode` om: `north` blijft `north`, `quest` wordt `target` met de plek van de open `go_to_place`-quest van de speler, anders `off`. Coördinaten gaan als gehele micrograden (het contract kent geen float).
- **Opnieuw gepubliceerd** bij een andere stand, een testopdracht geven of stoppen, een verplaatste of verwijderde plek van de open quest, koppelen, ontkoppelen en reset (dan `off`), een nieuw apparaat en na elke verbinding van de backend met de broker.
- **Koers:** kantelcorrectie met de versnellingsmeter en +2,5° afwijking (NL, 2026) voor het geografische noorden. De richting valt meestal tussen twee leds; de helderheid wordt over die twee verdeeld (8 leds = 45°). De nummering van de leds (`RING_CLOCKWISE`, van boven gezien) staat in `firmware/src/pins.h`; hoe de ring t.o.v. het kompasbordje ligt, legt de beheerder één keer vast met **Ring uitlijnen**.
- **GPS:** een fix telt vanaf 4 gebruikte satellieten; de positie wordt alleen in het geheugen gebruikt en verloopt na 15 s (privacy: zie [08](08-randvoorwaarden-en-scope.md)).
- **Kalibratie:** commando `calibrate_compass` (`seconds` 10–60, standaard 20): rondjes en achtjes draaien, de ring toont de voortgang. Daarna gaan offset en schaal per as naar NVS. Te weinig spreiding (minder dan 10 metingen, < 30 µT op een as of een verhouding tussen de assen > 2,5) → verworpen, de oude kalibratie blijft. Het onderdeel `compass` meldt "gekalibreerd" of "niet gekalibreerd".
- **Ring uitlijnen (fase 3b):** commando `align_ring` met `step` `start` (alleen led 0 brandt, hooguit 120 s, daarna vanzelf geannuleerd), `confirm` (vastleggen) of `cancel`. `confirm`/`cancel` zonder `start` → `invalid_args`; geen kompas, versnellingsmeter of verse metingen → `sensor_unavailable`. Het onderdeel `compass` meldt "niet gekalibreerd", "gekalibreerd, niet uitgelijnd", "gekalibreerd en uitgelijnd" of "uitgelijnd, niet gekalibreerd". Eerst kalibreren, dan uitlijnen.
- **Rekenwijze na uitlijnen:** bij `confirm` houdt de beheerder de koker rechtop met led 0 naar het (geografische) noorden. De firmware middelt de laatste ~1 s versnelling en gekalibreerd magneetveld en bewaart in NVS (`ring_align`) twee eenheidsvectoren in de assen van het bordje: *omhoog* (de as van de koker, tegen de zwaartekracht in) en *led 0* (het geografische noorden, loodrecht op omhoog). Daarna is de koers de richting van led 0: in het vlak van de ring (loodrecht op de opgeslagen as) is "naar het noorden" de richting zonder oostcomponent (as × oost, met oost = magneetveld × de huidige zwaartekracht-omhoog, dus met kantelcorrectie); de hoek van led 0 naar die richting, met de klok mee gezien vanaf de kop, is de koers. De naald (noorden en peiling naar het doel) gebruikt die hoek met led 0 als nulpunt en `RING_CLOCKWISE`. Staat de koker meer dan 50° uit de opgeslagen as, dan is er geen betrouwbare richting (zwak rondlopend licht). Zonder uitlijning geldt het oude gedrag: koers van +x van een plat bordje en `RING_LED0_DEG`. Zo maakt het niet uit hoe het bordje in de koker zit. `heading_deg` is na uitlijnen de richting van led 0.
- **Assen en stabiliteit (fase 3c, firmware 0.6.2):** versnelling, gyroscoop en kompas worden op ~40 Hz gelezen (LIS3MDL 80 Hz, LSM6DS3TR-C 104 Hz, gyro ±500 °/s). De zwaartekracht wordt afgevlakt (tau 0,3 s, met de gyro meegedraaid, minder gewicht bij |a| ver van 1 g). De koers gaat door een complementair filter: de gyro (draaisnelheid om "omhoog") voorspelt, het kompas corrigeert met tau 1 s (hooguit 45°/s); de nulpuntfout van de gyro wordt geleerd als het apparaat stilligt. Valt de kompaskoers weg (bijv. > 50° gekanteld), dan blijft de laatste koers 1 s staan. Zonder gyro: het oude gedrag. De assen van de LIS3MDL t.o.v. de versnellingsmeter staan als volledige omzetting in `MAG_AXES` (`pins.h`, bronas en teken per as, standaard gelijk), toegepast na de kalibratie; gemeten met `tools/compass_axes.py` op de live-diagnose `mag_x/y/z_ut`, `acc_x/y/z`, `tilt_deg` (alleen live). Na een nieuwe `MAG_AXES` opnieuw uitlijnen. Na een kalibratie (gelukt of verworpen) en na uitlijnen publiceert de firmware `components` opnieuw; de kaart Kompas toont de stand en de uitkomst.
- **Voorrang op de ring:** ringtest/satelliettest > kalibratie > uitlijnen > `signal` (sprint 6) > `unlinked` (rood knipperen) > kompas > kop. Een `signal` tijdens kalibreren of uitlijnen wordt niet later getoond.

### Wat er in het log komt

Het log bestaat uit **stukken van één minuut** (sprint 6). Een stuk gaat als JSON op het topic `log_chunk` (QoS 1, niet retained, ~1 KB):

`{"v":1,"session_id":"3f9a1c2e","seq":12,"boot_epoch":1762500000,"start_ms":720000,"activity":"sswwrrr…","steps":[0,1,3,…],"signals":[{"t":0,"gps_sats":7,"temp_c":12.3,"humidity":81.2,"wifi_rssi":-71,"battery_pct":88,"target_distance_m":42},…]}`

| Veld | Betekenis | Grenzen (contract) |
| :--- | :--- | :--- |
| `session_id` | Nieuw bij elke opstart (8 hextekens, willekeurig) | `^[0-9a-f]{8}$` |
| `seq` | Volgnummer van het stuk binnen de sessie | ≥ 0 |
| `boot_epoch` | Unix-seconden van de opstart (nu − uptime); `null` als de communicator sinds de opstart nooit NTP had | 1700000000…2147483647 of `null` (sleutel verplicht) |
| `start_ms` | Uptime van de eerste seconde van het stuk | uint32 |
| `activity` | Eén teken per seconde: `s` stil, `w` lopen, `r` rennen, `-` onbekend | `^[swr-]{1,60}$` |
| `steps` | Stappen per seconde, even lang als `activity` | 0…15 |
| `signals` | Elke 10 s één object; `t` = seconden sinds `start_ms` | hooguit 6, `t` oplopend |

Sleutels in `signals` (elk optioneel): `gps_sats` (0…50), `temp_c` (−40…85), `humidity` (0…100), `wifi_rssi` (−127…−1, `null` = gezocht maar niet zichtbaar, ontbreekt = niet gemeten), `battery_pct` (0…100) en `target_distance_m` (0…100000, alleen in kompasstand `target` met een fix). Er gaat nooit een GPS-positie mee. `lux` en `uv_index` zijn vervallen. Echte tijd van seconde *i*: `boot_epoch + start_ms/1000 + i`.

- **Activiteit (voorlopig):** de firmware rekent per seconde het stappentempo over een venster van 3 s: ≥ 2,5 stappen/s is `r`, ≥ 0,8 is `w`, anders `s` (`firmware/lib/activity`). Sprint 7 vervangt dit door de herkenning die met `record_raw` is afgesteld; het logformaat blijft gelijk.
- **Een stuk is korter dan 60 s** bij batterij onder 10 % of een gat van meer dan 2 s in het loggen.
- **Koers en diagnose** (`heading_deg`, `mag_*`, `acc_*`, `tilt_deg`, `target_bearing_deg`) zitten niet in het log, alleen in de telemetrie en de live-stream.

### Versturen en bevestigen

- De communicator verstuurt pas na NTP. Hij stuurt hooguit 4 stukken onbevestigd vooruit (`LOG_CHUNK_WINDOW`) en stuurt een stuk na 30 s zonder bevestiging opnieuw.
- De backend bevestigt elk opgeslagen (of al bekend) stuk op `log_chunk_ack` (`{"v":1,"session_id":"…","seq":12}`, QoS 1). Pas daarna wist de communicator het stuk.
- Dubbel = zelfde apparaat, `session_id` en `seq`: niet opnieuw opslaan, wel opnieuw bevestigen. Een ongeldig stuk krijgt geen bevestiging (waarschuwing in de backendlog).
- Stukken met `boot_epoch: null` worden opgeslagen en bevestigd, maar tellen niet mee voor rondjes.

### Opslag op de communicator

- **LittleFS**, op dezelfde partitie als de stem (geen nieuwe flash-indeling). De stukken staan als records van 220 B met CRC16 in bestanden van hooguit 60 stukken (`/log/<sessie>_<n>.bin`), plus een index met het hoogste bevestigde `seq` (`/log/index.bin`). Ongeveer 16 KB per uur: er past ruim meer dan de geëiste 8 uur.
- **Vol** (minder dan 64 KB vrij of 24 wachtende sessies): hij stopt met loggen, knippert oranje en meldt `storage_full` op het onderdeel `storage` en als logregel. Hij overschrijft niets.
- **Let op:** `pio run -t uploadfs` (de stem) wist ook het log. Eerst thuis laten synchroniseren (`watch_device.py` toont "alles bevestigd").

### Commando's

| Commando | Argumenten (grenzen) | Wat het apparaat doet | Bevestiging |
| :--- | :--- | :--- | :--- |
| `play_phrase` | `phrase`: een sleutel uit de lijst zinnen in het contract (bijv. `not_connected_log_in`, `connected_low_energy`) | Speelt de zin af | ack direct; `invalid_args` voor een onbekende sleutel, `not_found` als het bestand ontbreekt |
| `signal` | `pattern`: `contact` (enige waarde); `color`: `fire`, `wind`, `ice` of `water` | De kop flitst 4× in die kleur (200 ms aan, 200 ms uit) en gaat terug naar wat er was; bij het eerste contact in de kleur van het maatje. Een offline communicator krijgt hem niet | ack direct; `invalid_args` voor een onbekend patroon of onbekende kleur |
| `record_raw` | `seconds`: 10–60, standaard 30 | Kalibratiemodus: neemt ruwe IMU-data op en stuurt die direct door, om de drempels voor rennen af te stellen | ack direct, data na afloop |

Voor beheer en ontwikkeling (sprint 4):

| Commando | Argumenten (grenzen) | Wat het apparaat doet | Bevestiging |
| :--- | :--- | :--- | :--- |
| `blink` | `times`: 1–20 | Laat de led knipperen | ack direct |
| `ping` | geen | Niets; de backend meet de vertraging (`latency_ms` = ack − verzonden) | ack direct |
| `live` | `seconds`: 0–300, standaard 60 (`0` stopt); `rate_hz`: 1–10, standaard 5 | Stuurt heap, PSRAM, RSSI en chiptemperatuur op het topic `live` (QoS 0, niet retained, niet opgeslagen); stopt vanzelf, en bij verlies van de broker | ack direct; `busy` tijdens een OTA-update |
| `calibrate_compass` | `seconds`: 10–60, standaard 20 | Kalibreert het kompas in stappen (sprint 5b) | ack `ok` = gestart, `sensor_unavailable` zonder kompas; het resultaat als logregel en in het onderdeel `compass` |
| `align_ring` | `step`: `start`, `confirm`, `cancel` | Lijnt de led-ring uit op het kompas (sprint 5b, fase 3b): `start` laat led 0 branden (time-out 120 s), `confirm` legt de as en led 0 vast in NVS, `cancel` stopt | ack direct; `invalid_args` voor `confirm`/`cancel` zonder `start`, `sensor_unavailable` zonder kompas of bruikbare meting; logregels "Uitlijnen gestart", "Ring uitgelijnd", "Uitlijnen geannuleerd" |

| Topic | Richting | Wat |
| :--- | :--- | :--- |
| `telemetry` | apparaat → backend | Metingen elke 10 s, opgeslagen |
| `live` | apparaat → backend | Live metingen tijdens `live`, alleen doorgegeven aan de app |
| `status`, `info` | apparaat → backend (retained) | Online/offline; firmware, bord, IP en de reden van de laatste opstart (`reset_reason`, ook `ota_rollback`) |
| `log`, `ack` | apparaat → backend | Logregels en bevestigingen van commando's |
| `cmd` | backend → apparaat | Commando's |
| `log_chunk` | apparaat → backend (QoS 1) | Een stuk van het continue log (sprint 6) |
| `log_chunk_ack` | backend → apparaat (QoS 1) | De bevestiging van een opgeslagen stuk |
| `mode` | backend → apparaat (retained) | De toestand van de communicator (`unlinked`, `low_energy`, `connected`) |
| `compass` | backend → apparaat (retained) | De stand van het kompas (`off`, `north`, `target` met doel en straal) |

### Wat het apparaat zelf beslist

- **Op de controller:** de activiteit per seconde (stil, lopen of rennen); nu met de voorlopige regel op het stappentempo, vanaf sprint 7 met drempels die met `record_raw` zijn afgesteld. Ruwe IMU-data wordt buiten niet bewaard: twee uur aan ruwe meetwaarden past niet goed in het geheugen en is traag om te versturen.
- **In de backend:** of de speler binnen of buiten was (de buiten-score uit satellieten, het wifi-signaal, en temperatuur en vocht vergeleken met het weer), de renstukken en of de quest is gehaald. Zo kan de formule veranderen zonder opnieuw te flashen.

## Zonder verbinding

- De controller logt stand-alone naar zijn flashgeheugen, zonder verbinding met de backend.
- **Geheugen vol** (eis: minstens 8 uur niet-gesynchroniseerd log; zie "Opslag op de communicator"): hij stopt met opslaan, knippert oranje en meldt `storage_full`. Hij overschrijft niets.
- **Batterij onder 10%:** hij sluit het lopende stuk af en schrijft het weg; hij logt door tot 5% en stopt dan met loggen (geen deep sleep in de PoC).
- Er zijn geen actuatoren die iets gevaarlijks kunnen doen (alleen de led). Een veilige stand is niet nodig.

## Updates

- **Via USB:** `appcreator flash`, de eerste keer en na een nieuwe flash-indeling.
- **Via wifi (OTA):** met PlatformIO en ArduinoOTA in het thuisnetwerk (`appcreator flash --env ota` of `pio run -e ota -t upload`), beveiligd met `OTA_PASSWORD`. Er is één update-route; bijwerken via de backend of de app is een open vraag (`.docs/open-vragen/ota-via-backend.md`).
- **Rollback:** de flash heeft twee app-partities. Een nieuwe versie is pas goedgekeurd als de controller met de broker verbonden is. Lukt dat niet binnen 120 s met wifi, dan start de vorige versie weer en meldt `info` `reset_reason: ota_rollback`; de app toont dat op #9 Apparaten.
- Hoe het werkt en hoe je het doet: `docs/onderdelen/firmware.md` en `docs/beheer.md`.

## Fouten en veiligheid

- **Een stuk log komt dubbel binnen:** de backend herkent het aan apparaat, `session_id` en `seq`, slaat het één keer op en bevestigt het opnieuw.
- **Een commando komt dubbel binnen:** de communicator onthoudt de laatste 8 commando-id's (alle commando's) en bevestigt een herhaling zonder hem opnieuw uit te voeren.
- **`mode` komt opnieuw binnen met dezelfde waarde** (bijv. na een herverbinding): geen stem, de kop blijft gelijk.
- **Een stuk log komt niet aan:** de controller wist alleen bevestigde stukken en stuurt de rest bij de volgende verbinding opnieuw.

## Contractwijzigingen

De precieze vorm (topic, velden) bepaalt de skill `device-koppeling` per plak. Het plaknummer volgt uit de bouwvolgorde (ronde 9).

| Wijziging | Soort | Plak |
| :--- | :--- | :--- |
| `ping`, `live` en het topic `live`; foutcode `busy` | commando's + topic | 11 (gebouwd, sprint 4) |
| `psram_free` in de telemetrie; `ip` en `reset_reason` in `info` | meting + velden | 10 en 12 (gebouwd, sprint 4) |
| Topic `log_chunk` (`session_id`, `seq`, `boot_epoch`, `start_ms`, `activity`, `steps`, `signals`) | nieuw bericht/topic, apparaat naar backend | 27 (gebouwd, sprint 6) |
| Topic `mode` (retained) | topic, backend naar apparaat | gebouwd (onboarding, sprint 5) |
| `play_phrase` met de lijst zinnen | commando | gebouwd (onboarding, sprint 5) |
| `signal` (`contact` met een elementkleur) | commando | 29 (gebouwd, sprint 6) |
| Topic `log_chunk_ack` | bericht, backend naar apparaat | 27 (gebouwd, sprint 6) |
| Topic `components` (stand per onderdeel); sensorsleutels in de telemetrie (`temp_c`, `humidity`, `battery_pct`, `battery_v`, `gps_sats`, `steps`, `accel_g`, `heading_deg`, `mic_db`, `keypad_key`, `keypad_mv`, `button_pressed`); `test_led_ring`, `test_speaker`; `sensor_unavailable` | topic + metingen + commando's | 22 (gebouwd, 2026-11-03) |
| Topic `compass` (retained); `calibrate_compass`; metingen `target_distance_m`, `target_bearing_deg`; `heading_deg` gekalibreerd | topic + commando + metingen | 30 en 31 (gebouwd, sprint 5b) |
| `align_ring` (ring uitlijnen; `heading_deg` = richting van led 0) | commando | 30 en 31 (gebouwd, sprint 5b fase 3b) |
| Metingen `mag_x/y/z_ut`, `acc_x/y/z`, `tilt_deg` (alleen live, diagnose van de assen) | metingen | 30 en 31 (gebouwd, sprint 5b fase 3c) |
| `battery_pct` en `target_distance_m` in de `signals` van het log | meting | 27 (gebouwd, sprint 6) |
| ~~`lux`, `uv_index`~~ | vervalt (licht later als `brightness` van de camera) | — |
| ~~`start_quest`~~ | vervalt (de opdracht bestaat alleen in de backend) | — |
| `record_raw` met ruwe IMU-data | commando + bericht | volgt |
| `storage_full` | foutcode | 27 (gebouwd, sprint 6) |
