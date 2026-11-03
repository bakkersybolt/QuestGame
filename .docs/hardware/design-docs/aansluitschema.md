---
bijgewerkt: 2026-11-03
status: vastgesteld 2026-11-03 (akkoord Sybolt)
doelgroep: Claude Code (firmware)
eisen: [HW-01, HW-02, HW-03, HW-04, HW-05, HW-06, HW-07, HW-08, HW-10, HW-11, HW-12, HW-14]
bronnen:
  - .docs/hardware/design-docs/componenten.md
  - .docs/hardware/design-docs/bekabeling.md
  - Kabelschema communicator https://claude.ai/artifact/KDpENkyCsGsMyFRvyPK8NY (2026-11-02, draadkleuren en stekkers)
  - https://wiki.dfrobot.com/DFR0975-U/
---

# Aansluitschema communicator (testset)

Eén bron van waarheid voor de firmware: welke module op welke pin, welke bus, welk adres en welke voeding. Geldt voor de **testset op de DFRobot FireBeetle 2 ESP32-S3-U (N16R8)**. Het eigen controllerbord komt later en krijgt een eigen versie van dit document.

Regels voor wie dit leest:
- GPIO-nummers zijn leidend. Het label op de print (D2, A4, …) staat erbij om te controleren.
- Een pin die hier niet staat, is niet aangesloten. Gebruik hem niet zonder dit document bij te werken.
- Pinnen 4–8, 39–42, 45, 46, 48 zijn van de camera. Ook als ze op de header "vrij" lijken.

## 1. Pintabel (machine-leesbaar)

| GPIO | Label print | Functie | Richting | Randapparaat ESP32-S3 | Module | Pull | Opmerking |
| ---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | SDA | I2C-A SDA | bidir | I2C0 | camera SCCB, IMU/kompas, SHT41, GPS (+ AXP313A) | extern (op modules) | gedeeld met camera |
| 2 | SCL | I2C-A SCL | uit | I2C0 | idem | extern | gedeeld met camera |
| 43 | TX | I2C-B SDA | bidir | I2C1 | MAX17048 | extern (10 kΩ op ADA-5580) | UART0 niet gebruiken; console via USB-CDC |
| 44 | RX | I2C-B SCL | uit | I2C1 | MAX17048 | extern | idem |
| 17 | SCK | SD CLK | uit | SPI2 (FSPI) | microSD ADA-254 | – | |
| 15 | MOSI | SD MOSI (DI) | uit | SPI2 | microSD | – | |
| 16 | MISO | SD MISO (DO) | in | SPI2 | microSD | – | |
| 9 | D7 | SD CS | uit | GPIO | microSD | – | |
| 12 | D12 | I2S BCLK | uit | I2S1 | versterker MAX98357 | – | |
| 13 | D11 | I2S LRC (WS) | uit | I2S1 | versterker | – | |
| 14 | D10 | I2S DIN (DOUT van ESP32) | uit | I2S1 | versterker | – | |
| 47 | D14 | PDM CLK | uit | I2S0 (PDM RX) | microfoon SPM1423 | – | knop op het bord hangt ook aan 47; niet indrukken |
| 11 | A5 | PDM DATA | in | I2S0 (PDM RX) | microfoon | – | |
| 18 | D6 | led-data | uit | RMT | led-ring SK6812, 8 leds (zie §5) | – | |
| 10 | A4 | keypad ADC | analoog in | ADC1_CH9 | keypad 1x4 via weerstandsladder | extern 10 kΩ naar 3V3 | ADC1 verplicht (werkt naast wifi) |
| 3 | D2 | duimknop | in | GPIO / RTC (ext0-wake) | duimknop | intern pull-up | actief laag |
| 45 | – | XCLK | uit | LEDC/cam | camera | – | vast op het bord |
| 39, 40, 41, 4, 7, 8, 46, 48 | – | Y2…Y9 | in | LCD_CAM | camera | – | Y2=39 Y3=40 Y4=41 Y5=4 Y6=7 Y7=8 Y8=46 Y9=48 |
| 6 | – | VSYNC | in | LCD_CAM | camera | – | |
| 42 | – | HREF | in | LCD_CAM | camera | – | |
| 5 | – | PCLK | in | LCD_CAM | camera | – | |
| 21 | D13 | led op het bord | uit | GPIO | – | – | **reserve** |
| 38 | D3 | – | – | – | – | – | **reserve** |
| 0 | D9 | BOOT | – | – | – | – | niet gebruiken |

Camera: PWDN en RESET zijn geen GPIO (op het bord vast). In `esp_camera`: `pin_pwdn = -1`, `pin_reset = -1`.

## 2. I2C-bussen en adressen (7-bit)

| Bus | Pinnen | Adres | Module | Bibliotheek / opmerking |
| :--- | :--- | :--- | :--- | :--- |
| A (I2C0) | SDA 1, SCL 2 | 0x1C | LIS3MDL kompas (ADA-5543) | Adafruit LIS3MDL |
| A | | 0x20 | GPS L76K (Gravity TEL0157) | DFRobot_GNSS, schuifje op I2C. Niet 0x10 |
| A | | 0x30 | OV2640 SCCB | via `esp_camera`; deelt de bus |
| A | | 0x36 | AXP313A camera-voeding | **alleen bij bordversie V1.1 of ouder**; zie §7 |
| A | | 0x44 | SHT41 temp/vocht (ADA-5776) | Adafruit SHT4x |
| A | | 0x6A | LSM6DS3TR-C beweging + stappen (ADA-5543) | Adafruit LSM6DS |
| B (I2C1) | SDA 43, SCL 44 | 0x36 | MAX17048 batterijmeter (ADA-5580) | Adafruit MAX1704X |

Geen adresbotsingen binnen een bus. Bus B bestaat omdat MAX17048 en AXP313A allebei vast op 0x36 zitten. Kloksnelheid: 100 kHz om te beginnen (lange Qwiic-keten + camera), 400 kHz mag als de scan stabiel is.

**Verwachte I2C-scan:** bus A `0x1C 0x20 0x30 (0x36) 0x44 0x6A` · bus B `0x36`.

Volgorde Qwiic-keten bus A: FireBeetle → ADA-5543 → SHT41 → GPS (GPS aan het eind, via Qwiic → Gravity, per draad: SDA→D/T, SCL→C/R, GND→−, 3V3→+).

## 3. Voeding

```
18650 XTAR 3500 mAh (PCM) ─ aan/uit ─ MAX17048 JST IN ─ JST OUT ─ FireBeetle BAT
                                                                    │
                        USB-C (lader ETA6003, 1 A) ─────────────────┤
                                                                    ├─ 3V3-regelaar → rail 3V3
                                                                    └─ VCC-pin → rail VBAT
```

| Rail | Bron | Spanning | Modules |
| :--- | :--- | :--- | :--- |
| 3V3 | 3V3-pin FireBeetle | 3,3 V | ESP32, camera (via bord), IMU/kompas, SHT41, GPS, MAX17048-logica, microSD (op pin "5V" van ADA-254), microfoon, keypad-ladder |
| VBAT | VCC-pin FireBeetle | batterij 3,0–4,2 V; **~5 V als USB erin zit** | versterker MAX98357 (VIN), led-ring SK6812 |
| GND | GND-pin | 0 V | alle modules |

Verdeelbordje (gaatjesprint, 3 rijen) verdeelt 3V3, VBAT en GND.

**Stroombudget "rondje" (wifi uit), schatting:**

| Verbruiker | mA |
| :--- | ---: |
| ESP32-S3 actief, wifi uit | 45 |
| GPS L76K | 35 |
| Led-ring 8 leds op 20 % | 40 |
| Camera als lichtmeter, 1 s per 10 s (~80 mA) | 8 |
| IMU, kompas, SHT41, mic, MAX17048, versterker stand-by, SD rust | 6 |
| **Totaal** | **~135 (reken 160)** |

3500 mAh × 0,8 bruikbaar / 160 mA ≈ **17 uur**. Eis is 1–2 uur: ruim.

**Piek (slechtste geval):** 3V3-rail ~650 mA (wifi 350 + camera 150 + SD 100 + GPS 40), VBAT-rail ~1,3 A (versterker 0,8 + leds vol wit 0,5). Uit de cel ~2 A.

## 4. Per module

| Module | Pinnen module → FireBeetle | Voeding |
| :--- | :--- | :--- |
| IMU + kompas ADA-5543 | Qwiic: SDA→1, SCL→2 | 3V3 |
| SHT41 ADA-5776 | Qwiic doorgelust | 3V3 |
| GPS L76K | Gravity D/T→1, C/R→2 (via keten) | 3V3 |
| MAX17048 ADA-5580 | Qwiic: SDA→43, SCL→44; JST IN/OUT in de batterijdraad | 3V3 |
| Camera OV2640 | 24-pin FPC, zie §1 | via bord |
| Versterker MAX98357 | BCLK→12, LRC→13, DIN→14; SD/GAIN niet aangesloten | VBAT |
| Speaker 8 Ω 2 W | aan versterker (PH2.0) | – |
| Microfoon M5 PDM | CLK→47, DATA→11 | 3V3 (**nooit VBAT**) |
| microSD ADA-254 | CLK→17, DI→15, DO→16, CS→9 | 3V3 op pin "5V" |
| Led-ring SK6812 | DIN→18 | VBAT |
| Keypad 1x4 | ladder → 10 | 3V3 (pull-up) |
| Duimknop | signaal→3, andere kant GND | – |

## 5. Gedrag dat de firmware moet weten

- **Camera:** AXP313A eerst aanzetten (alleen bij V1.1, `DFRobot_AXP313A::enableCameraPower(OV2640)`). XCLK starten op 20 MHz; bij strepen of GPS-storing naar 10 MHz. Camera als lichtmeter: belichting (AEC) en versterking (AGC) uitlezen; ~1 s aan per 10 s, niet tegelijk met een GPS-meting.
- **I2C bus A delen met de camera:** `esp_camera` laten werken met de bestaande I2C0-driver (`sccb_i2c_port = 0`) of de bus pas daarna initialiseren; niet twee drivers op GPIO 1/2.
- **UART0 op 43/44:** console via USB-CDC (Arduino: `USB CDC On Boot` aan). De ROM-bootloader zendt bij elke reset kort op GPIO 43; dat is onschuldig voor de MAX17048.
- **I2S:** microfoon op I2S0 (PDM RX kan op de S3 alleen op I2S0), versterker op I2S1 (standaard I2S, 16 bit). Versterker heeft geen uit-pin aangesloten: stilte = nullen sturen.
- **Led-ring:** SK6812, 8 leds, aansturen via RMT op GPIO 18. Kleurvolgorde (GRB of GRBW) bij de eerste test controleren. **Helderheid begrenzen op max ~50 %**; normaal 20 %. Op USB is VCC ~5 V: dan kan de 3,3 V-data te zwak zijn (flikkeren).
- **Keypad (ladder, 10 kΩ pull-up):** verwachte spanning op GPIO 10: geen knop ~3,3 V · knop 1 ~0 V · knop 2 (2,2 kΩ) ~0,6 V · knop 3 (4,7 kΩ) ~1,05 V · knop 4 (10 kΩ) ~1,65 V. ADC-attenuatie 11 dB, drempels halverwege, debounce ~30 ms, één knop tegelijk. Definitieve waarden na meting.
- **Duimknop:** `INPUT_PULLUP`, actief laag. Kort < ~600 ms = rondje start/stop; lang = praten (HW-11). Kan als ext0-wake uit deep sleep.
- **GPS:** alleen afstand berekenen, geen posities bewaren of versturen (privacy). Aantal satellieten mag wel (buiten-score).
- **Batterij:** % en spanning uit MAX17048 op bus B. Laden kan alleen met de schakelaar aan.
- **Stroompieken:** niet tegelijk camera-foto + speaker vol + leds fel.

## 6. Conflicten en controles (nagerekend)

| # | Bevinding | Gevolg |
| :--- | :--- | :--- |
| 1 | AXP313A en MAX17048 beide 0x36 | opgelost met bus B (43/44) |
| 2 | GPS L76K is 0x20, niet 0x10 (oude docs) | `componenten.md` bijwerken |
| 3 | Oude docs: "12 van 12 pinnen, geen reserve" | klopt niet: 38 en 21 vrij |
| 4 | GPIO 47 = knop op het bord, nu mic-CLK | knop op het bord niet gebruiken |
| 5 | GPIO 3 is een strapping-pin (JTAG-keuze) | onschuldig zolang de eFuse niet gezet is; pull-up is goed |
| 6 | Pinout-wiki DFRobot is op D6/D10 tegenstrijdig | pintabel volgt de pinoutkaart op het bord van Sybolt (D6=18, D10=14) |
| 7 | Mic op I2S0, versterker op I2S1 | moet zo; PDM RX alleen op I2S0 |
| 8 | 3V3-piek ~650 mA, max regelaar onbekend | meten in de piektest |

## 7. Nog te controleren vóór de firmware

- **Bordversie (opdruk onderkant):** DFRobot zegt dat alleen V1.1 en ouder een AXP313A hebben; V1.2+ heeft gewone regelaars. Bij V1.2: geen 0x36 op bus A en geen AXP-aanroep. Bus B voor de MAX17048 blijft dan zo (werkt ook, en het eigen bord kan later kiezen).
- Kleurvolgorde led-ring (GRB/GRBW).
- Weerstandswaarden keypad na meting.
- Grove-draden mic: welke is CLK en welke DATA (opdruk).

## Reserve
GPIO 38 en 21. Voorstel als ze later nodig zijn: 38 = SD-pin versterker (uitzetten) of IMU-interrupt (stappen/wake); 21 = led op het bord voor debug.
