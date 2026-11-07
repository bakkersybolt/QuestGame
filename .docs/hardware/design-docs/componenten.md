---
bijgewerkt: 2026-11-03
eisen: [HW-01, HW-02, HW-03, HW-04, HW-05, HW-06, HW-07, HW-08, HW-09, HW-10, HW-11, HW-12, HW-14]
besluiten:
  - .docs/hardware/brainstorm/hardware-stack/besluit.md
  - .docs/hardware/brainstorm/behuizing-basis/besluit.md
---

# Componenten

## Samenvatting
Het hart is een **ESP32-S3 met 16 MB flash en 8 MB PSRAM**. Alle sensoren hangen aan één I2C-bus met Qwiic-stekkers. Camera, audio, leds, knop en microSD hebben elk een eigen vaste aansluiting. Nu testen we met een FireBeetle 2-ontwikkelbord; het eindapparaat krijgt een eigen smal controllerbord met dezelfde ESP32-S3-module, waar dezelfde modules op aansluiten.

## Onderdelen

| Onderdeel | Type | Aansluiting | Stroom | Afmeting | Prijs (indicatie) | Leverancier |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Controller | DFRobot FireBeetle 2 ESP32-S3-U (N16R8, camera-FPC, lader 1 A) | – | ~45 mA (wifi uit), ~110 mA wifi | 60 × 25,4 mm | €23,60 | Tinytronics |
| Camera | OV2640, 24-pin, 75 mm-flex; **ook lichtmeter** (sinds 2026-10-27) | DVP (FPC) + SCCB 0x30 | 0 / ~60–100 mA als lichtmeter / ~100–300 mA bij foto | lens ~8 mm | al in huis | – |
| Beweging + kompas | Adafruit LSM6DS3TR-C + LIS3MDL (ADA-5543), met stappenteller | I2C 0x6A + 0x1C, Qwiic | ~1 mA | ~25 × 25 mm | €21,77 | Kiwi |
| GPS | DFRobot Gravity GNSS L76K, antenne aan kabel | I2C 0x20 (Gravity) | ~30–40 mA | bordje + patch-antenne | €20,27 | Tinytronics |
| ~~Licht/UV~~ | ~~Adafruit LTR390 (ADA-4831)~~ **vervallen 2026-10-27**: de camera meet het licht | ~~I2C 0x53~~ | – | – | – | – |
| Temp/vocht | Adafruit SHT41 (ADA-5776) | I2C 0x44, Qwiic | <0,1 mA | 25 × 18 mm | €6,40 | Kiwi |
| Batterijmeter | Adafruit MAX17048 (ADA-5580) | I2C 0x36 op eigen bus B, Qwiic; JST-PH in/uit | <0,1 mA | 25 × 18 mm | €6,88 | Kiwi |
| ~~Draairing~~ | ~~Arduino Modulino Knob~~ **vervallen 2026-10-27**: past niet in Ø34 | ~~I2C 0x76~~ | – | – | – | – |
| Keypad | 1x4-membraankeypad (Tinytronics SKU 001341) | weerstandsladder op 1 ADC-pin (alternatief 4 GPIO + GND) | ~0 | ~69 × 20 × 1 mm (schatting, nameten) | ~€1,50 | Tinytronics |
| Microfoon | M5Stack PDM Unit (SPM1423) | PDM (2 pinnen), Grove | ~1 mA | 24 × 24 mm | €5,45 | Tinytronics |
| Versterker | DFRobot MAX98357 I2S 2,5 W | I2S (3 pinnen) | ~2 mA stand-by / piek ~0,8 A | klein | €9,08 | Tinytronics |
| Speaker | 8 Ω 2 W met JST-PH | analoog | – | 37 × 18 × 9, met lipjes 55 lang (gemeten 2026-11-01) | €3,63 | Tinytronics |
| Opslag | Adafruit microSD-breakout (ADA-254) + SanDisk 32 GB | SPI (4 pinnen) | ~1 / ~80 mA bij schrijven | – | ~€8 + ~€10 | Kiwi / elders |
| Led-kop | SK6812-ring, 8 leds | 1-draads (1 pin) | ~40 mA op 20 % | ~32 mm | €4,84 | Tinytronics |
| ~~Symboolstrook~~ | ~~losse pixel-leds~~ **vervallen 2026-10-27** (besluit Sybolt) | – | – | – | – | – |
| Duimknop | microswitch | GPIO (1 pin) | 0 | – | al in huis | – |
| Batterij | XTAR 18650 3500 mAh, beveiligd (PCM) | JST-PH | – | Ø 18,4 × 69 mm | €12,09 | Kiwi |
| Aan/uit | schuifschakelaar | in de batterijdraad | – | – | ~€1 | – |

## Opbouw
- **I2C-keten:** FireBeetle → beweging/kompas → SHT41 → MAX17048 → GPS. De camera gebruikt dezelfde I2C-pinnen (SCCB). *(LTR390 en draairing vervallen 2026-10-27.)*
- **Voeding:** 18650 → aan/uit → MAX17048 (in/uit) → batterijaansluiting van de FireBeetle. Laden via USB-C op de FireBeetle (1 A). Leds gevoed uit de batterijspanning.
- **Plaatsing in de staaf (eindapparaat)**, volgens [`behuizing-basis`](../brainstorm/behuizing-basis/besluit.md):

| Zone | Wat | Waarom |
| :--- | :--- | :--- |
| Punt van de kop | Camera door het gat van de led-ring, achter een helder krasvast venster | Camera kijkt waar de kop op wijst; meet ook het licht |
| Kop | Led-ring in doorschijnende kap; GPS-patch ~45° schuin naast de camera | Gloeit rondom; GPS half naar de lucht in holster én hand (nog testen) |
| Ringzone (vaste band) | Rooster: microfoon boven, kompas ertussen, speaker + versterker onder | Gaten mogelijk omdat de band niet draait |
| Schacht | Keypad 1x4 en duimknop bovenop; chassis met FireBeetle + 18650, batterijmeter, microSD | Beschermd; bord en cel passen naast elkaar in 34 mm |
| Achterkant | USB-C en microSD op het eindvlak, aan/uit verzonken en SHT41-ventilatie in de zijkant, koordoog | Ver van de warmte van chip, leds en batterij |

- **Aandachtspunten:**
  - Camera (lichtmeter) achter een helder venster; de leds van de kop mogen er niet in schijnen.
  - Temp/vocht thermisch scheiden; SHT4x met PTFE-filterkapje overwegen tegen spatwater.
  - Kompas ver van de speakermagneet; na inbouw kalibreren.
  - GPS-antenne niet achter de led-ring of onder de camera-flex; geen batterij of metaal erboven; beugels om de kop zonder metaal.

## Voor de implementatie
- **Pinnen en adressen:** leidend is [`aansluitschema.md`](aansluitschema.md) (2026-11-03). Reserve: GPIO 38 en 21.
- **I2C-adressen:** bus A (GPIO 1/2): 0x1C kompas · 0x20 GPS · 0x30 camera · 0x36 AXP313A (alleen bord V1.1) · 0x44 temp/vocht · 0x6A beweging. Bus B (GPIO 43/44): 0x36 batterijmeter. Zie [`aansluitschema.md`](aansluitschema.md).
- **Stroombudget:** ~160 mA gemiddeld → ~18 uur op 3500 mAh; laden ~4 uur. Zie de berekening in [`behuizing-basis`](../brainstorm/behuizing-basis/besluit.md).
- **Camera als lichtmeter:** helderheid uit de automatische belichting (sluitertijd + versterking); kort aan (~1 s per 10 s), niet tegelijk met een GPS-meting. Besluit 2026-11-07: licht telt in de PoC nog niet mee in de buiten-score; later als `brightness` (zie [ontwerp 03](../../ontwerp/03-hardware-en-koppeling.md)).
- **Keypad:** weerstandsladder op 1 ADC-pin; de firmware herkent één knop tegelijk.
- **Rekenkracht:** 2 kernen op 240 MHz met vectorinstructies; genoeg voor herkenning van een gesproken woord of simpele beeldherkenning op het apparaat.
- **Opslag:** log in interne flash, foto's en audio op microSD.
- **GPS L76K:** via I2C met de DFRobot-bibliotheek (eigen registerprotocol); alleen afstand berekenen, geen posities bewaren.
- **Camera:** bij strepen door de lange flex de XCLK verlagen (bijv. 10 MHz). Lagere klok helpt ook tegen storing op de GPS.
- **Stappen:** de IMU heeft een hardware-stappenteller.

## Nog open
- Eigen controllerbord (KiCad-ontwerp, WROOM-1 N16R8 of WROOM-2 N32R16V).
- Voeding eindapparaat: lader met power path en 3,3 V-buck-boost op het eigen bord.
- Werkt de M5Stack PDM-unit op 3,3 V? Na levering nagaan.
- Behuizing (HW-15): zie [`behuizing.md`](behuizing.md). Inlogcode (HW-13).
- GPS-plaatsing buiten testen (satellieten en SNR, holster en hand).
- Hoe de speler gewekte wachters ziet zonder symboolstrook (game-design).
