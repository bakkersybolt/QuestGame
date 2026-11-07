---
onderwerp: Kompas op de led-ring
categorie: onderdeel
trefwoorden: [kompas, compass, led-ring, noorden, doel, go_to_place, testopdracht, kalibreren, calibrate_compass, heading_deg, target_distance_m, gyroscoop, assen, compass_axes, MAG_AXES]
code:
  - contract/messages.json
  - backend/app/services/compass.py
  - backend/app/services/quest_catalog.py
  - backend/app/iot/dynsec.py
bijgewerkt: sprint-5b
---

# Kompas op de led-ring

> Concept (fundament sprint 5b). Wordt aan het eind van de sprint bijgewerkt met hoe het echt werkt.

De led-ring van de communicator werkt als kompasnaald. De beheerder kiest per apparaat de stand op #9
(`devices.compass_mode`): `off`, `north` of `quest`.

## Van stand naar bericht

De backend publiceert het retained topic `devices/<id>/compass` (QoS 1). Het contract kent `quest` niet; de backend
rekent het om in `services/compass.py`:

| `compass_mode` | Bericht |
| :--- | :--- |
| `off` | `{"v":1,"mode":"off"}` |
| `north` | `{"v":1,"mode":"north"}` |
| `quest`, open `go_to_place`-quest van de gekoppelde speler met een plek die niet `dismissed` is | `{"v":1,"mode":"target","lat_e6":…,"lon_e6":…,"radius_m":…}` |
| `quest` in alle andere gevallen | `off` |

Coördinaten gaan als gehele micrograden, want het contract kent geen kommagetallen. `DeviceRead.compass` geeft de app
de stand en het doel (quest, plek, straal), zonder coördinaten.

## Testopdracht

`POST /player/test-quest` maakt een `go_to_place`-quest (bron `test`); een andere open quest wordt `cancelled`.
`DELETE /player/test-quest` zet de testquest op `cancelled`. Alleen de beheerder.

## Koers in de firmware

`sensors` leest versnelling, gyroscoop en magneetveld op ~40 Hz. `lib/compass` (`compass_filter`) vlakt de
zwaartekracht af, rekent de koers met kantelcorrectie en houdt hem stil met de gyroscoop (complementair filter: gyro
voor de korte termijn, kompas corrigeert met tau 1 s). Valt de kompaskoers kort weg, dan blijft de laatste koers 1 s
staan. De assen van het kompas t.o.v. de versnellingsmeter staan in `MAG_AXES` in `firmware/src/pins.h`; meet ze met
`tools/compass_axes.py` (zie [Beheer](../beheer.md)). De live-stream bevat daarvoor `mag_x/y/z_ut`, `acc_x/y/z` en
`tilt_deg`.

## Privacy

De communicator gebruikt zijn GPS-positie alleen in het geheugen. Alleen `target_distance_m` en `target_bearing_deg`
gaan naar de backend.

## Zie ook

- [Koppeling met de hardware](koppeling.md)
- [Onboarding](onboarding.md)
