---
aangemaakt: 2026-10-29
bron: gebruiker
blokkeert: sprint-6 plak 16
gerelateerd:
  - .docs/ontwerp/03-hardware-en-koppeling.md
  - .docs/hardware/design-docs/componenten.md
  - .docs/sprints/sprint-4-communicatie/bouwplan.md
---

# Komt het rondje-log op de microSD-kaart of in de interne flash?

## Context

In `componenten.md` staat: "log in interne flash, foto's en audio op microSD". De gebruiker vroeg bij het voorbereiden van sprint 4 of de microSD (32 GB) niet beter is voor het rondje-log.

In sprint 4 krijgt de flash (16 MB) de indeling 2× 6 MB app + ~3,9 MB LittleFS. Daarmee kunnen beide opties nog: de LittleFS is groot genoeg voor een log van uren, of voor een reservebuffer als de SD faalt.

## Opties

1. **Op de microSD**: veel ruimte (8 uur log is daar niets), en het past bij foto's en audio die er toch al komen. Tijdens het rennen kan de kaart haperen of loskomen, schrijven kost ~80 mA, en een kaart kan kapot of vol raken.
2. **In de interne flash (LittleFS, ~3,9 MB)**: robuust tegen schokken, zuinig en geen losse onderdelen. De ruimte is beperkt: genoeg voor uren log in tekstregels, maar het is goed om dat na te rekenen.
3. **Op de microSD, met de flash als reserve (aanbevolen)**: het log gaat naar de SD. Lukt schrijven niet (kaart weg of kapot), dan gaat het door in LittleFS. Dit is het robuustst, maar ook de meeste code.

## Besluit

_Nog open. Beslissen bij het voorbereiden van sprint 6 (plak 16), als de SD-breakout is aangesloten._
