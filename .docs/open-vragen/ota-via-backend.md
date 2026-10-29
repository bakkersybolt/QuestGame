---
aangemaakt: 2026-10-29
bron: gebruiker
blokkeert: kan wachten
gerelateerd:
  - .docs/sprints/sprint-4-communicatie/bouwplan.md
  - .docs/ontwerp/03-hardware-en-koppeling.md
  - .claude/rules/koppeling-rules.md
---

# Moet de controller later ook via de backend (zonder laptop) bijgewerkt kunnen worden?

## Context

In sprint 4 komt OTA met PlatformIO (ArduinoOTA): de laptop stuurt nieuwe firmware rechtstreeks naar de controller in het thuisnetwerk (`pio run -e ota -t upload`). Dat volstaat zolang de controller thuis is en de beheerder een laptop met PlatformIO heeft. Ligt de controller later bij de kinderen, of zijn er meer controllers, dan wil je misschien een update starten vanuit de app.

De regel in `.claude/rules/koppeling-rules.md` zegt dat het apparaat alleen via MQTT met de backend praat ("geen HTTP vanaf het apparaat").

## Opties

1. **Via MQTT in stukken (aanbevolen)**: de beheerder uploadt een `.bin` in de app. De backend stuurt hem in stukken van ~4 KB over MQTT, en de controller vraagt steeds het volgende stuk, zodat hij na een onderbreking verder kan. Dit past bij de regel en gebruikt de bestaande broker-rechten. Het werkt lokaal en via `wss://` op dezelfde manier. Kost een fase werk (contract, backend, firmware, scherm).
2. **HTTPS-download van de backend**: de controller downloadt de `.bin` met `esp_https_ota` via een link die kort geldig is. Minder firmwarecode en sneller. Daarvoor moet de regel worden aangepast, en er komt een tweede toegangsweg (een token) naast MQTT.
3. **Niet doen**: PlatformIO-OTA blijft de enige route.

## Besluit

_Nog open._
