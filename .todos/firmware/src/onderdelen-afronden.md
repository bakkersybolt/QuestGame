---
aangemaakt: 2026-11-03
bron: agent (onderdelen-overzicht)
prioriteit: laag
bestanden:
  - firmware/lib/inputs/src/keypad_ladder.cpp
  - firmware/src/led_ring.cpp
  - firmware/src/storage.cpp
  - firmware/src/sensors.cpp
---

# Onderdelen afstellen na de eerste test op de hardware

## Wat

- **Keypad:** de drempels in `keypad_ladder.cpp` komen uit de verwachte spanningen. Lees `keypad_mv` per toets af
  in de app en zet de echte waarden in de code en in §5 van het aansluitschema.
- **Led-ring:** de kleurvolgorde staat op GRB. Kloppen de kleuren niet, dan is de ring GRBW (`NEO_GRBW`).
- **Kompas:** `heading_deg` is niet gekalibreerd (geen hard-iron-correctie, geen kanteling).
- **microSD:** alleen of er een kaart is bij het opstarten of bij een nieuwe poging; een kaart die eruit gaat wordt
  nog niet opgemerkt. Hoort bij het schrijven naar de kaart.
- **Microfoon:** controleer welke Grove-draad CLK en welke DATA is; omgewisseld geeft "geen signaal".

## Waarom

Dit kan pas met de echte hardware; firmware 0.3.0 is alleen gecompileerd en met de simulator getest.
