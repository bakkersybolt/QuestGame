---
aangemaakt: 2026-11-07
bron: agent (sprint 5, fase 1)
prioriteit: laag
bestanden:
  - backend/app/api/v1/endpoints/devices.py
  - backend/app/iot/broker.py
---

# Retained `mode` wissen bij het verwijderen van een apparaat

## Wat

`DELETE /api/v1/devices/{id}` verwijdert het broker-account, maar de retained waarde op `devices/<id>/mode` blijft op
de broker staan. Wis hem bij het verwijderen met een lege retained publish (het apparaat zelf mag niet op `mode`
publiceren, dus `simulate_device.py --clear-retained` kan het niet).

## Waarom

Een nieuw apparaat met dezelfde `device_id` krijgt anders bij de eerste verbinding de oude `mode` (bijv.
`low_energy`) tot de backend opnieuw verbindt en alle modes publiceert. `Broker.publish` neemt nu alleen een dict;
voor een lege payload is een kleine uitbreiding nodig.
