---
aangemaakt: 2026-10-27
status: besloten
onderwerp: hardware-stack en testset
eisen: [HW-01, HW-02, HW-03, HW-04, HW-05, HW-06, HW-07, HW-08, HW-09, HW-10, HW-11, HW-12, HW-14]
vastgelegd_in:
  - .docs/hardware/design-docs/componenten.md
  - .docs/hardware/design-docs/stuklijst.md
  - .docs/hardware/design-docs/bekabeling.md
---

# Hardware-stack en testset: besluit

> **Gewijzigd op 2026-10-27** (zie [`behuizing-basis`](../behuizing-basis/besluit.md)): de LTR390 (licht/UV), de Modulino Knob (draairing) en de symboolstrook vervallen. De camera meet het licht en een keypad 1x4 vervangt de draairing in de testset. De tabellen hieronder tonen de stand van het oorspronkelijke besluit.

## Vraag
Welke elektronica krijgt de communicator, zodat alle functies uit het game-design (ook de functies die pas later vrijkomen: microfoon, speaker, camera, GPS-afstand) er vanaf het begin in zitten en later alleen de software verandert? En welke onderdelen bestellen we om daar nu mee te testen?

Extra eisen van Sybolt (27-10):
- Vaste connectors, zo veel mogelijk I2C met doorplugbare kabels; geen breadboards.
- Eén controllerbord waar alle externe hardware op aansluit, ook camera en microfoon, zodat elk deel los te vervangen of te upgraden is.
- Genoeg opslag voor foto's en vooraf opgeslagen audioberichten.
- Reserve voor 1–2 extra modules en genoeg rekenkracht voor latere uitbreidingen.
- Sensoren moeten op de plek kunnen zitten waar ze goed werken (licht bovenin de kop, temp/vocht bij ventilatie, mic achter het rooster).
- Aantal knoppen en leds ligt niet vast; een fysieke aan/uit-schakelaar mag, ook als het verhaal dan iets moet veranderen.

## Besluit
**Twee stappen:**
1. **Testset (nu besteld, 27-10-2026):** een ESP32-S3-ontwikkelbord met losse modules, aangesloten met vaste stekkers. Zie de stuklijst.
2. **Eindapparaat (later):** een eigen, smal controllerbord (~30 × 100 mm) met een **ESP32-S3-WROOM-1 N16R8** (of WROOM-2 N32R16V), microSD-slot, lader met batterijbeveiliging, versterker, batterijmeter en IMU op het bord, en stekkers voor alle plaatsgevoelige modules (GPS, licht/UV, temp/vocht, microfoon, camera, draairing, leds, speaker, knop). De modules uit de testset gaan 1-op-1 mee.

**Kern van de testset**

| Functie | Keuze |
| :--- | :--- |
| Controller | DFRobot FireBeetle 2 ESP32-S3-U (16 MB flash, 8 MB PSRAM, camera-FPC, lader 1 A) |
| Camera | OV2640 met 75 mm-flex (al in huis); OV3660 later als upgrade op dezelfde stekker |
| Beweging + kompas | Adafruit LSM6DS3TR-C + LIS3MDL (ADA-5543), met stappenteller |
| GPS | DFRobot Gravity GNSS L76K, via I2C, antenne aan kabel |
| Licht/UV | Adafruit LTR390 (ADA-4831) |
| Temp/vocht | Adafruit SHT41 (ADA-5776) |
| Batterijmeter | Adafruit MAX17048 (ADA-5580) |
| Opslag | Adafruit microSD-breakout (ADA-254) + 32 GB-kaart; log blijft in de interne flash |
| Microfoon | M5Stack PDM Unit (SPM1423) |
| Versterker + speaker | DFRobot MAX98357 I2S 2,5 W + speaker 8 Ω 2 W |
| Draairing | Arduino Modulino Knob (I2C, 30 klikjes, drukken) |
| Led-kop | SK6812-ring, 8 leds |
| Symboolstrook | eigen losse pixel-leds, doorgelust op de led-ring |
| Duimknop | eigen microswitch |
| Batterij | XTAR 18650 3500 mAh **met beveiliging (PCM)**, in houder met veercontacten |
| Aan/uit | schuifschakelaar in de batterijdraad |

## Kaders
- **Wel:** alle sensoren op één I2C-bus (Qwiic-keten); camera, audio, leds, knop en microSD met losse Dupont-draadjes op de pinnen van het bord; voeding met JST-PH. Alleen beveiligde Li-ion-cellen. Fysieke aan/uit-schakelaar.
- **Niet:** breadboards; onbeveiligde cellen; analoge versterkers (de ESP32-S3 heeft geen DAC); ESP32-CAM of WROOM-32 (te weinig pinnen of geheugen); SIM-/LTE-modules (buiten verbinden willen we niet).

## Overwogen en afgewezen
| Optie | Waarom niet |
| :--- | :--- |
| Seeed XIAO ESP32S3 Sense als hart | Klein en compleet (camera, mic, SD), maar weinig pinnen, lader van maar 100 mA, en geen losse vervangbare camera/mic |
| Waveshare ESP32-S3-CAM (alles op één bord) | Maat onzeker voor 34 mm, niet modulair |
| M5Stack AtomS3R + Grove-units | Camera vast in de module, geen microSD, units te grof voor de koker |
| AZ-Delivery WROOM-32 / ESP32-CAM (al in huis) | WROOM-32: geen PSRAM, 4 MB flash; ESP32-CAM: camera en SD bezetten bijna alle pinnen. Wel bruikbaar om op tafel losse sensoren te proberen |
| LilyGO T-SIM7080G-S3 | Compleet (18650, lader, SD, camera, GPS), maar 110 × 32 × 20 mm past niet in 34 mm, en het grootste deel is een ongebruikt LTE-modem |
| ESP32-P4 | Meer rekenkracht, maar geen wifi aan boord, meer stroom |
| Adafruit PA1010D als GPS | Kleiner en Qwiic, maar €13 duurder; de L76K heeft een losse antenne die makkelijk in de kop past |
| Generieke modules met pinnetjes (Elektronicavoorjou) | Belangrijkste onderdelen niet leverbaar; kost meer pinnen (encoder, UART-GPS) |
| Kiwi 4400 mAh-pack | Twee cellen naast elkaar, past niet in de koker |

## Berekeningen

**Stroombudget (gemiddeld tijdens een rondje)**

| Onderdeel | mA |
| :--- | ---: |
| ESP32-S3 actief, wifi uit | ~45 |
| GPS | ~30–40 |
| IMU + kompas + licht + vocht + batterijmeter | ~1 |
| Draairing | ~5 |
| Leds (kop ~20 % + symbolen gedimd) | ~50 |
| Mic, speaker, camera, SD (kort gebruik) | ~20 |
| Verlies regelaar | ~15 |
| **Totaal** | **~165** |

- 18650 3500 mAh, ~3000 mAh bruikbaar: **~18 uur** spelen (eis: 1–2 uur). Bij veel licht en audio ~12 uur.
- Laden met 1 A: ~4 uur tot vol.
- Pieken: speaker ~0,8 A, camera + wifi ~0,5 A.

**Pinnen op de FireBeetle (testset)**

| Functie | Pinnen |
| :--- | ---: |
| Camera (incl. I2C, gedeeld met de sensoren) | 14 |
| PDM-microfoon | 2 |
| I2S-versterker | 3 |
| microSD (SPI) | 4 |
| Leds | 1 |
| Duimknop | 1 |
| **Gebruikt van de ~12 vrije** | **11** |

Eigen bord (WROOM-1 N16R8): ~28 van ~33 pinnen, ~5 vrij plus onbeperkt I2C-modules.

**I2C-adressen:** 0x10 GPS · 0x1C kompas · 0x30 camera (SCCB) · 0x36 batterijmeter · 0x44 temp/vocht · 0x53 licht/UV · 0x6A beweging · 0x76 draairing. Geen botsingen.

**Opslag:** foto 1024 × 768 ~100–150 KB; audio 30 s ruw ~1 MB; log ~50–100 KB per uur. microSD 32 GB voor foto's en audio; het log in de interne flash.

**Past het in 34 mm (eindapparaat):** bord van 25 mm breed en een 18650 (Ø 18 mm) passen naast elkaar. Koorde van 25 mm op ≤ 11,5 mm uit het midden van een cirkel met straal 17 mm; er blijft ~10 mm hoogte voor het bord.

## Gevolgen voor de game
- Alle functies uit het game-design zijn hardwarematig gedekt, ook de latere (stem, camera, GPS-afstand, stappen).
- **Nieuw: kompas.** Bruikbaar voor speurtochten ("richt de kop naar het noorden"). Eenmalig kalibreren (rondjes draaien) kan een spelmoment zijn. Zie `open-vragen/kompas-op-communicator.md`.
- **Nieuw: fysieke aan/uit-schakelaar.** Het verhaal moet uitleggen dat de communicator aan en uit gaat (bijv. samen met "laten rusten"). Zie `open-vragen/aan-uit-schakelaar-communicator.md`.
- Speeltijd ruim boven de eis, dus ook ruimte voor uitbreidingen.
- Inlogcode (HW-13) en behuizing (HW-15) zijn nog niet uitgewerkt.

## Input voor Claude Code
- `ontwerp/03`: hardware-stack bijwerken naar de tabel hierboven (ESP32-S3 N16R8, LSM6DS3TR-C + LIS3MDL, L76K via I2C, LTR390, SHT41, MAX17048, PDM-mic, MAX98357, Modulino Knob, SK6812-leds, microSD).
- Rondje starten/stoppen met de duimknop (de open vraag over de knop is daarmee beantwoord); wifi-verlies kan als terugval blijven.
- Log naar interne flash; foto's en audio naar microSD.
- Stappen tellen in de IMU zelf (hardware-stappenteller).
- `battery_pct` uit de MAX17048.
- Kompaskoers als nieuwe meting (alleen richting, geen positie).
- Camerakloksnelheid instelbaar (lagere klok bij de 75 mm-flex als het beeld strepen geeft).
- Leds: één WS2812/SK6812-ketting (8 kop + symbolen).
- Pinindeling volgt de bekabeling in `design-docs/bekabeling.md`.

## Open vragen
- Eigen controllerbord: wie tekent het (KiCad), en WROOM-1 N16R8 of WROOM-2 N32R16V.
- Voeding eindapparaat: lader met power path en 3,3 V-buck-boost op het eigen bord.
- Behuizing (HW-15): UV-venster, ventilatie voor temp/vocht, rooster, holster.
- Inlogcode op de communicator (HW-13).
- Kompas en aan/uit-schakelaar in het verhaal: zie de twee nieuwe open vragen.
