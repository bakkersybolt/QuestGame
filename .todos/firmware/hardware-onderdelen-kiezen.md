---
aangemaakt: 2026-10-24
bron: gebruiker
prioriteit: middel
bestanden:
  - firmware/platformio.ini
  - .docs/ontwerp/03-hardware-en-koppeling.md
---

# Exacte hardware-onderdelen van de controller kiezen

## Wat

De basisopzet staat in `.docs/ontwerp/03-hardware-en-koppeling.md`. Kies per onderdeel het exacte type en werk daarna `board` in `firmware/platformio.ini` en de tabel "Hardware-stack" bij:

- Microcontroller: ESP32-S3 met PSRAM (bijv. Seeed XIAO ESP32S3 Sense of ESP32-S3-DevKitC)
- Bewegingssensor (IMU): MPU-6050 of LSM6DS3 (I2C)
- Licht/UV: LTR390 of BH1750 (I2C)
- GPS: u-blox NEO-M8N of NEO-6M (UART)
- Temperatuur/vocht: BME280 of SHT31 (I2C)
- Led: ingebouwd of RGB (GPIO)
- Voeding: LiPo met laadcircuit, doel 1 à 2 uur speeltijd

## Waarom

In ronde 3 van de ontwerpsessie is alleen de basisopzet vastgelegd. De exacte onderdelen bepalen de pinnen, bibliotheken en het stroomverbruik. Ze moeten vaststaan voordat de eerste firmwareplak met echte sensoren wordt gebouwd. Tot die tijd werken de plakken met de simulator.
