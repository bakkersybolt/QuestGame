---
onderwerp: Berichtenlogboek (Debug-tab)
categorie: onderdeel
trefwoorden: [debug, logboek, ruwe berichten, mqtt, afgekeurd, journal, raw, gps, microfoon, fout zoeken]
code:
  - backend/app/iot/journal.py
  - backend/app/iot/service.py
  - frontend/src/components/devices/DebugPanel.vue
  - frontend/src/lib/deviceParts.ts
bijgewerkt: debug-berichtenlogboek
---

# Berichtenlogboek (Debug-tab)

Om te zien wat er precies tussen een controller en de backend gaat, houdt de backend de ruwe MQTT-berichten bij. De tab **Debug** van een apparaat toont ze per onderdeel.

## Hoe het werkt

Elk bericht op een apparaattopic komt ook ruw in een logboek in het geheugen van de backend (`app/iot/journal.py`). Dat geldt in beide richtingen: binnenkomende berichten in `IotService._on_message`, verzonden `cmd`'s via de hook `on_sent` van de `Broker`. Dynsec-verkeer komt er niet in.

- Per apparaat blijven de laatste 2000 berichten bewaard, van hooguit 50 apparaten. Een payload wordt ingekort tot 4096 tekens. Na een herstart van de backend is het logboek leeg.
- Elk bericht wordt tegen het contract gecontroleerd. Afgekeurde berichten (geen JSON, verkeerde `v`, onbekende soort, ongeldig veld) blijven bewaard, met `valid: false` en de reden in `error`. De gewone verwerking negeert ze zoals voorheen.
- Live gaat elk bericht als event `{type: "raw", seq, at, device_id, direction, topic, kind, size, raw, parsed, valid, error}` over `/api/v1/devices/stream`. De geschiedenis haal je op met `GET /api/v1/devices/<id>/messages?limit=&kind=&direction=` (nieuwste eerst).
- De frontend toont dit op de tab **Debug** van een apparaat (`DebugPanel.vue`). Welk bericht bij welk onderdeel hoort, bepaalt `tagMessages` in `frontend/src/lib/deviceParts.ts`:
  - meetsleutels in `telemetry`/`live`;
  - het testcommando en zijn ack;
  - onderdelen die veranderd zijn in `components`;
  - woorden in een logregel.

## Diagnose van GPS en microfoon

Kies je op de Debug-tab de GPS of de microfoon, dan zet **Diagnose aan** het commando `diag` voor 2 minuten aan (`DiagCard.vue`, hulpfuncties in `frontend/src/lib/diag.ts`). De controller stuurt dan elke seconde een `diag`-bericht.

- **GPS:** stand van de I2C-bus, het id van de module, satellieten gebruikt en in zicht, fix, HDOP, UTC-tijd en de NMEA-zinnen. Een lopende UTC-tijd zonder satellieten betekent dat de module werkt maar niets ontvangt. De positie haalt de firmware er zelf uit (`firmware/lib/nmea`).
- **Microfoon:** de pinnen en het kanaal, niveau, gemiddelde en min/max per venster, de tellers van I2S en de volledige uitslag van beide proeven (klok- en datawisselingen).

## Beheer en valkuilen

- Zie je een bericht in de firmwarelog maar niet hier? Dan kwam het niet bij de broker aan (wifi, MQTT-verbinding) of op een topic buiten het contract.
- Het logboek gebruikt geen database. Met 50 apparaten van 2000 berichten van hooguit 4 KB blijft het onder een paar honderd MB, en in de praktijk ver daaronder.

## Zie ook

- [Koppeling met de hardware](koppeling.md)
