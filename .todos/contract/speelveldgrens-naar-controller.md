---
aangemaakt: 2026-10-25
bron: agent
prioriteit: laag
bestanden:
  - contract/messages.json
  - backend/app/iot/contract.py
  - firmware/lib/contract/
---

# De speelveldgrens naar de controller sturen

## Wat

Stuur de cirkel van het speelveld naar de ESP32: middelpunt (basis), straal en waarschuwingsstraal, en eventueel de
questdoelen (nummer, lat/lon). Dan kan de controller met GPS het lampje oranje of rood zetten. Dat is
`circle_zone(d, r, marge)` uit sprint 2, maar dan op het apparaat.

## Waarom

In speelveld 2.0 (sprint 2) liggen de cirkel en de veelhoek klaar in de backend en in `playfield.json`. De
GPS-grensbewaking zelf staat buiten de scope van de PoC (`08-randvoorwaarden-en-scope.md`, punt 2). Ze kan pas met
de GPS-driver uit sprint 7.

## Aanpak

Volg de skill `device-koppeling`: eerst een commando (bijv. `set_playfield`) in `contract/messages.json`, daarna
backend, firmware en simulator samen. Houd het bericht klein. De veelhoek is niet nodig: de controller meet alleen
de afstand tot de basis. Gebruik dezelfde testgevallen als `test_playfield_projection.py` in de native tests van de
firmware.
