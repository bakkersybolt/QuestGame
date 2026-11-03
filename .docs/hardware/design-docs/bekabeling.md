---
bijgewerkt: 2026-11-03
eisen: [HW-01, HW-03, HW-05, HW-08, HW-09, HW-10, HW-11, HW-12, HW-14]
besluiten:
  - .docs/hardware/brainstorm/hardware-stack/besluit.md
  - .docs/hardware/brainstorm/behuizing-basis/besluit.md
---

# Bekabeling testset

## Samenvatting
Elke kabel vanaf de controller begint met een **female Dupont-stekker** op de pinheaders van de FireBeetle, behalve batterij (JST-PH) en camera (24-pin flex). Alle sensoren zitten op één Qwiic-keten. Schema om te bekijken: https://claude.ai/artifact/KDpENkyCsGsMyFRvyPK8NY

## Onderdelen

| # | Van → naar | Kabel | Draden |
| :--- | :--- | :--- | :--- |
| 1 | FireBeetle I2C → beweging/kompas | Qwiic naar female Dupont | 3V3, GND, SDA, SCL |
| 2 | Beweging/kompas → SHT41 → MAX17048 | Qwiic JST-SH 4-pin | doorgelust *(LTR390 en draairing vervallen 2026-10-27)* |
| 3 | MAX17048 → GPS L76K | Qwiic naar male pins + Gravity naar female Dupont | per draad koppelen: 3V3 op +, GND op −, SDA op D, SCL op C |
| 4 | FireBeetle → microfoon | Grove naar female Dupont | klok, data, 3V3, GND |
| 5 | FireBeetle → versterker | Dupont female-female | VIN, GND, BCLK, LRC, DIN |
| 6 | Versterker → speaker | JST-PH 2-pin (aan de speaker) | + / − |
| 7 | FireBeetle → microSD | Dupont female-female | 3V, GND, CLK, DO, DI, CS |
| 8 | FireBeetle → led-ring | Dupont female met open eind, aan de ring gesoldeerd | VCC (batterij), GND, DIN |
| 9 | ~~Led-ring → pixel-leds~~ | **vervallen 2026-10-27** (symboolstrook vervallen) | – |
| 10 | FireBeetle → duimknop | Dupont female met open eind, aan de switch gesoldeerd | GPIO, GND |
| 11 | FireBeetle → camera | 24-pin flex | – |
| 12 | 18650 → aan/uit → MAX17048 IN | schakelaar in de rode draad + JST-PH-stekker | + / − |
| 13 | MAX17048 OUT → FireBeetle BAT | JST-PH 2-pin, beide kanten stekker | + / − |
| 14 | FireBeetle → keypad 1x4 | Dupont female met open eind, aan een weerstandsladder gesoldeerd | 3V3, GND, ADC (5 draden van het keypad op de ladder) |
| 15 | microSD-breakout → achterkant | microSD-verlengflex | – |

## Opbouw
- Op een header-pin past één Dupont-stekker. Daarom hangt de GPS aan het eind van de Qwiic-keten en niet apart op de I2C-pinnen.
- Eenmalig solderen: pinheaders op FireBeetle en microSD, draadjes aan de led-ring, weerstandsladder voor het keypad, schakelaar en stekker aan de batterijhouder.

## Voor de implementatie
- Pinnummers, bussen en adressen staan in [`aansluitschema.md`](aansluitschema.md) (2026-11-03). De MAX17048 hangt niet aan het eind van de Qwiic-keten maar op een eigen I2C-bus (GPIO 43/44); de GPS zit aan het eind van de keten op bus A.

## Nog open
- **Polariteit:** JST-PH-stekkers verschillen per merk; controleren voor het inpluggen.
- Heeft de DFRobot-versterker pinnen of een PH2.0-aansluiting? Bij PH2.0 is een PH2.0-naar-Dupont-kabel nodig.
- Werkt de M5Stack PDM-unit op 3,3 V?
