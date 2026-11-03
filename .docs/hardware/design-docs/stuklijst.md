---
bijgewerkt: 2026-10-27
eisen: [HW-01, HW-02, HW-03, HW-04, HW-05, HW-06, HW-07, HW-08, HW-09, HW-10, HW-11, HW-12, HW-14]
besluiten:
  - .docs/hardware/brainstorm/hardware-stack/besluit.md
  - .docs/hardware/brainstorm/behuizing-basis/besluit.md
---

# Stuklijst

## Samenvatting
De testset is **besteld op 27-10-2026** bij Tinytronics en Kiwi Electronics, aangevuld met kleine onderdelen elders. Totaal ~€190 inclusief kabels. Prijzen incl. btw; "~" is een schatting.

## Onderdelen

| # | Onderdeel | Type | Aansluiting | Stroom | Afmeting | Prijs | Leverancier |
| :--- | :--- | :--- | :--- | :--- | :--- | ---: | :--- |
| 1 | Controller | DFRobot FireBeetle 2 ESP32-S3-U (005099) | – | ~45 mA | 60 × 25,4 mm | €23,60 | Tinytronics |
| 2 | GPS | DFRobot Gravity GNSS L76K (005105) | I2C | ~30–40 mA | – | €20,27 | Tinytronics |
| 3 | Versterker | DFRobot MAX98357 I2S 2,5 W (004604) | I2S | piek ~0,8 A | – | €9,08 | Tinytronics |
| 4 | Speaker | Speakerset 8 Ω 2 W JST-PH (003415) | JST-PH | – | 37 × 18 × 9, met lipjes 55 lang (gemeten 2026-11-01) | €3,63 | Tinytronics |
| 5 | Microfoon | M5Stack PDM Unit SPM1423 (002997) | PDM, Grove | ~1 mA | 24 × 24 mm | €5,45 | Tinytronics |
| 6 | ~~Draairing~~ | ~~Arduino Modulino Knob (007139)~~ **vervallen 2026-10-27**: past niet in Ø34; indien al besteld als reserve | I2C, Qwiic | – | 41 × 26 mm | €13,92 | Tinytronics |
| 7 | Led-kop | SK6812-ring 8 leds zwart (002400) | 1-draads | ~40 mA | – | €4,84 | Tinytronics |
| 8 | Batterijhouder | 1× 18650 met draden | – | – | – | ~€2 | Tinytronics |
| 9 | Beweging + kompas | Adafruit LSM6DS3TR-C + LIS3MDL (ADA-5543) | I2C, Qwiic | ~1 mA | – | €21,77 | Kiwi |
| 10 | Temp/vocht | Adafruit SHT41 (ADA-5776) | I2C, Qwiic | <0,1 mA | 25 × 18 mm | €6,40 | Kiwi |
| 11 | ~~Licht/UV~~ | ~~Adafruit LTR390 (ADA-4831)~~ **vervallen 2026-10-27**: de camera meet het licht; indien al besteld als reserve/vergelijking in de testset | I2C, Qwiic | – | 25 × 18 mm | €5,80 | Kiwi |
| 12 | Batterijmeter | Adafruit MAX17048 (ADA-5580) | I2C, Qwiic | <0,1 mA | 25 × 18 mm | €6,88 | Kiwi |
| 13 | Opslag | Adafruit microSD-breakout (ADA-254) | SPI | ~1 mA | – | ~€8 | Kiwi |
| 14 | Batterij | XTAR 18650 3500 mAh beveiligd (18650-350PCM) | JST-PH | – | Ø 18,4 × 69 mm | €12,09 | Kiwi |
| 15 | Geheugenkaart | SanDisk High Endurance 32 GB | – | – | – | ~€10 | elders |
| 16 | Aan/uit | schuifschakelaar | – | – | – | ~€1 | Tinytronics |
| 17 | Keypad | 1x4-membraankeypad (SKU 001341) | weerstandsladder, 1 ADC-pin | ~0 | ~69 × 20 × 1 mm (schatting) | ~€1,50 | Tinytronics |
| 18 | microSD-verlengkabel | microSD-naar-microSD-flex, voor de kaart aan de achterkant | – | – | lengte nog kiezen | ~€3–5 | nog kiezen |
| 19 | Weerstanden keypad | 4–5 stuks voor de weerstandsladder (waarden kiest Claude Code) | – | – | – | ~€1 | Tinytronics |

**Al in huis:** OV2640-camera met 75 mm-flex (nu ook lichtmeter), microswitch (duimknop). Losse pixel-leds: niet meer nodig (symboolstrook vervallen 2026-10-27). Ook aanwezig maar niet gebruikt: AZ-Delivery WROOM-32 en ESP32-CAM.

## Kabels

| Verbinding | Kabel | Aantal | Leverancier |
| :--- | :--- | :--- | :--- |
| Controller → sensorketen (I2C) | Qwiic naar female Dupont, 150 mm (Adafruit 4397) | 1 | Kiwi |
| Tussen de Qwiic-modules | Qwiic JST-SH 4-pin, 100 mm (4210) en 200 mm (4401) | 2 + 2 | Kiwi |
| Einde keten → GPS | Qwiic naar male pins (Adafruit 4209) + Gravity naar female Dupont (meestal in de GPS-doos) | 1 + 1 | Kiwi / Tinytronics |
| Controller → microfoon | Grove naar female Dupont | 1 | Tinytronics |
| Controller → versterker (5) en microSD (6) | Dupont female-female 10 cm (set) | 1 set | Tinytronics |
| Controller → led-ring (3) en duimknop (2) | Dupont female met open eind 20 cm (open eind solderen) | 1 set | Tinytronics |
| Batterijhouder → aan/uit → batterijmeter | JST-PH 2-pin stekker met draad | 1 | Kiwi / Tinytronics |
| Batterijmeter → controller | JST-PH 2-pin, stekker aan beide kanten | 1 | Kiwi |

## Opbouw
Zie [`bekabeling.md`](bekabeling.md) voor het aansluitschema.

## Voor de implementatie
- Alle sensoren via I2C; de I2C-adressen en de pinindeling staan in [`componenten.md`](componenten.md).
- Totaal: Tinytronics ~€83, Kiwi ~€67, elders ~€10, kabels ~€20–25.

## Nog open
- Stuklijst van het eindapparaat (eigen controllerbord, behuizing, holster).
- Is de LTR390 al besteld? Zo ja: bewaren als reserve en om de lichtmeting van de camera mee te vergelijken.
- Welk microSD-verlengkabeltje (lengte, type) voor de testset.
