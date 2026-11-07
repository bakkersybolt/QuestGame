---
onderwerp: Kompas op de led-ring
categorie: onderdeel
trefwoorden: [kompas, compass, led-ring, naald, noorden, doel, go_to_place, testopdracht, test-quest, cancelled, kalibreren, calibrate_compass, uitlijnen, align_ring, heading_deg, target_distance_m, gyroscoop, filter, assen, MAG_AXES, RING_CLOCKWISE, compass_axes, naald loopt weg]
code:
  - contract/messages.json
  - backend/app/services/compass.py
  - backend/app/iot/service.py
  - backend/app/services/quest_catalog.py
  - frontend/src/components/devices/DeviceCompassCard.vue
  - firmware/src/compass.cpp
  - firmware/lib/compass/
  - tools/compass_axes.py
bijgewerkt: sprint-5b
---

# Kompas op de led-ring

De led-ring van de communicator werkt als kompasnaald. De beheerder kiest per apparaat de stand op #9, kaart
**Kompas** (`devices.compass_mode`, migratie `0007_compass`). Waarom zo: `.docs/ontwerp/03-hardware-en-koppeling.md`.

## Van stand naar bericht

De backend publiceert het retained topic `devices/<id>/compass` (QoS 1). Het contract kent `quest` niet;
`resolve_compass_message` in `services/compass.py` rekent het om:

| `compass_mode` | Bericht |
| :--- | :--- |
| `off` | `{"v":1,"mode":"off"}` |
| `north` | `{"v":1,"mode":"north"}`, ook ontkoppeld (op de ring wint dan `unlinked`) |
| `quest`, open `go_to_place`-quest van de gekoppelde speler met een plek die niet `dismissed` is | `{"v":1,"mode":"target","lat_e6":…,"lon_e6":…,"radius_m":…}` |
| `quest` in alle andere gevallen | `off` |

Coördinaten gaan als gehele micrograden. `DeviceRead.compass` geeft de app stand en doel, zonder coördinaten. Maak een `DeviceRead` altijd met `device_read(db, device)`: `compass` is geen kolom.

| `publish_compass` (`iot/service.py`) draait na | Wanneer |
| :--- | :--- |
| Stand of testopdracht | `PUT /devices/{id}/compass`, `POST`/`DELETE /player/test-quest` |
| Apparaat | nieuw apparaat, koppelen (`auth.py`), ontkoppelen, reset |
| Plek van de open quest | verplaatst (PATCH met `lat`/`lon`) of verwijderd (een OSM-plek wordt `dismissed`), in `play_area.py` |
| Broker | elke verbinding (`publish_all_compass`) |

## Testopdracht

`POST /player/test-quest` (`give_test_quest`) maakt een `go_to_place`-quest met bron `test` (straal 5–30 m). Een
andere open quest, zoals de onboardingquest, wordt `cancelled`.
`DELETE /player/test-quest` zet een open testquest op `cancelled`. Alleen de beheerder; foutcodes in
`backend/tests/test_contract_compass.py`.

## Firmware

| Wat | Waar |
| :--- | :--- |
| Topic lezen, NVS (`compass`, `compass_cal`, `ring_align`), kalibreren, uitlijnen, ring tekenen | `firmware/src/compass.cpp` |
| Kalibratie, koers met kantelcorrectie (+2,5° afwijking), afstand en peiling | `lib/compass/src/compass_math.*` |
| Filter: gyroscoop + kompas | `lib/compass/src/compass_filter.*` |
| Ringpatronen en voorrang | `lib/compass/src/compass_ring.*` |
| Assen en richting van de ring | `firmware/src/pins.h` (`MAG_AXES`, `RING_CLOCKWISE`, `RING_LED0_DEG`) |

- `sensors` levert versnelling, gyroscoop en magneetveld op ~40 Hz. Het filter: de gyroscoop voorspelt, het kompas
  stuurt langzaam bij (tau 1 s); valt de koers weg, dan blijft de laatste 1 s staan.
- `calibrate_compass` (10–60 s) meet min/max per as; verworpen bij te weinig spreiding, dan blijft de oude.
- `align_ring` (`start`/`confirm`/`cancel`, time-out 120 s) legt "omhoog" en de richting van led 0 vast. Daarna is
  `heading_deg` de richting van led 0. Meer dan 50° gekanteld: een zwak rondlopend licht.
- Voorrang op de ring: tests > kalibratie > uitlijnen > `unlinked` > kompas > kop.
- `detail` van het onderdeel `compass` zegt of het kompas gekalibreerd en uitgelijnd is. De kaart toont die en de
  uitkomst uit de logregels van `compass.cpp` ("Kompas gekalibreerd", "Kalibratie verworpen", "Ring uitgelijnd").
- De live-stream bevat `mag_x/y/z_ut`, `acc_x/y/z` en `tilt_deg` voor `tools/compass_axes.py`.

## Privacy

De GPS-positie blijft in het geheugen van de communicator. Alleen `target_distance_m` en `target_bearing_deg` gaan
mee, in stand `target` met een fix (vanaf 4 satellieten).

## Beheer en valkuilen

- Loopt de naald weg bij kantelen, meet dan de assen met `compass_axes.py`, zet `MAG_AXES`, flash via OTA en lijn
  opnieuw uit. Draait het licht verkeerd mee, zet dan `RING_CLOCKWISE` om. Zie [Beheer](../beheer.md).
- Zonder hardware: de simulator volgt `compass`, logt dezelfde regels en laat de afstand van 60 naar 0 m lopen
  (e2e: `frontend/e2e/compass.spec.ts`).

## Zie ook

- [Koppeling met de hardware](koppeling.md)
- [Firmware](firmware.md)
- [Onboarding](onboarding.md)
