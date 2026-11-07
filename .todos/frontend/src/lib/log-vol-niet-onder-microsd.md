---
aangemaakt: 2026-11-07
bron: agent
prioriteit: laag
bestanden:
  - frontend/src/lib/deviceParts.ts
  - firmware/src/components.cpp
---

# "Log vol" niet onder het onderdeel microSD tonen

## Wat

De firmware (0.7.0) meldt een vol log op flash (`storage_full`) bij het onderdeel `storage`. De app noemt dat
onderdeel **microSD** (`frontend/src/lib/deviceParts.ts`), maar het log staat op LittleFS in de flash, niet op de
microSD. Gevonden bij het bijwerken van de documentatie na sprint 6.

## Waarom

Een beheerder die "storage_full" bij **microSD** ziet, gaat de kaart controleren in plaats van de communicator thuis
te laten synchroniseren.

## Aanpak

Het label van `storage` verbreden (bijv. "Opslag (flash en microSD)"), of `storage_full` op een eigen onderdeel
melden (contract, firmware, backend en simulator samen, skill `device-koppeling`).
