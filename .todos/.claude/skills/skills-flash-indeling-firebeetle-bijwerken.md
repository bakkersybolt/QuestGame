---
aangemaakt: 2026-10-29
bron: agent
prioriteit: laag
bestanden:
  - .claude/skills/esp32-development/SKILL.md
  - .claude/skills/device-koppeling/SKILL.md
---

# Skills bijwerken naar de flash-indeling van de FireBeetle

## Wat

Twee skills noemen nog de oude indeling van `esp32dev`:

- `esp32-development/SKILL.md` ("Geheugen en TLS"): "De partitie-indeling is `min_spiffs.csv` (1,9 MB per app, twee partities voor OTA)".
- `device-koppeling/SKILL.md` ("BLE-instellen aanzetten", stap 2): "(partitie 1,9 MB)".

Sinds sprint 4 fase 1 is dat `firmware/partitions_16MB.csv`: twee app-partities van 6 MB, LittleFS (`spiffs`, ~3,9 MB)
en een coredump-partitie op de FireBeetle 2 ESP32-S3-U (N16R8).

## Waarom

Een agent die de skill volgt, rekent de 85 %-grens van de flash anders uit of zoekt `min_spiffs.csv`. Gezien bij het
bouwen van sprint 4 fase 1. Skills wijzigen alleen na akkoord van de gebruiker, daarom niet meteen aangepast.

## Aanpak

Beide zinnen vervangen door de nieuwe indeling, met een verwijzing naar `firmware/partitions_16MB.csv`. Kan mee met
de evaluatie van het sprintverslag van sprint 4.
