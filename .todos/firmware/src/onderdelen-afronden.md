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

- **Keypad:** staat uit sinds firmware 0.3.1 (`KEYPAD_ENABLED=0`): de pin bleef op ~0 V zonder toets (pull-up of
  ladder niet goed). Na het repareren: `KEYPAD_ENABLED=1`, en een toets die vanaf het opstarten ingedrukt lijkt moet
  `error` geven in plaats van `ok`. Daarna de drempels in `keypad_ladder.cpp` komen uit de verwachte spanningen. Lees `keypad_mv` per toets af
  in de app en zet de echte waarden in de code en in §5 van het aansluitschema.
- **Led-ring:** de kleurvolgorde staat op GRB. Kloppen de kleuren niet, dan is de ring GRBW (`NEO_GRBW`).
- **Kompas:** `heading_deg` is niet gekalibreerd (geen hard-iron-correctie, geen kanteling).
- **microSD:** alleen of er een kaart is bij het opstarten of bij een nieuwe poging; een kaart die eruit gaat wordt
  nog niet opgemerkt. Hoort bij het schrijven naar de kaart.
- **Microfoon:** firmware 0.3.1 zoekt zelf de draadvolgorde en het kanaal. Werkt hij omgewisseld, pas dan de draden
  of `pins.h` aan.

## Waarom

Dit kan pas met de echte hardware; firmware 0.3.0 is alleen gecompileerd en met de simulator getest.
