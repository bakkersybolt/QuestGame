---
aangemaakt: 2026-10-29
bron: gebruiker
prioriteit: laag
bestanden:
  - firmware/scripts/ota_env.py
---

# OTA-upload: eerst controleren of de controller bereikbaar is

## Wat

`firmware/scripts/ota_env.py` controleert voor de upload of poort 3232 op `OTA_HOST` bereikbaar is (de naam
opzoeken plus een korte UDP/TCP-test, of `ping`). Lukt dat niet, dan stopt het script met een Nederlandse melding:
staat de controller aan en op dezelfde wifi, en heeft het programma toestemming voor "Lokaal netwerk" in macOS.

## Waarom

In sprint 4 gaf espota "Host firebeetle.local Not Found", terwijl de echte oorzaak de macOS-toestemming was
(verbetervoorstel 3 in het sprintverslag).
