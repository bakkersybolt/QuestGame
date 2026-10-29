---
name: device-koppeling
description: "Wijzigt de koppeling tussen de ESP32-firmware en de backend: een meting, commando, foutcode of bericht toevoegen of veranderen in contract/messages.json en daarna op alle plekken tegelijk (firmware, backend, simulator, frontend, tests, docs). Ook voor testen zonder hardware met de simulator (tools/simulate_device.py), BLE-instellen aanzetten en een nieuwe sensor of actuator aansluiten. Gebruik bij elk werk aan contract/, firmware/lib/contract/, backend/app/iot/ of tools/."
---

# Device-koppeling

De ESP32 en de backend praten alleen via de broker, volgens `contract/messages.json`. Elke wijziging raakt meerdere plekken. Deze skill zorgt dat ze samen veranderen, zodat firmware en backend elkaar blijven begrijpen. Lees eerst `docs/onderdelen/koppeling.md` en, als die er is, `.docs/ontwerp/03-hardware-en-koppeling.md`.

## Vaste volgorde

Werk in deze volgorde en controleer na elke stap:

| # | Plek | Wat | Controle |
| :--- | :--- | :--- | :--- |
| 1 | `contract/messages.json` | De wijziging, met beschrijving | geldige JSON |
| 2 | `backend/app/iot/contract.py` | Constanten, Pydantic-model, `COMMAND_ARGS` | `cd backend && .venv/bin/pytest tests/test_contract.py` faalt nog alleen op de firmware |
| 3 | `firmware/lib/contract/src/` | `contract.h` (constanten), `messages.h/.cpp` (bouwen en lezen) en `firmware/test/test_contract/` | `cd firmware && pio test -e native` |
| 4 | `firmware/src/` | De module die het gebruikt (`commands.cpp`, `main.cpp`, een nieuwe sensormodule) | `cd firmware && pio run -e dev && pio run -e prod` |
| 5 | `backend/app/iot/handlers.py` en endpoints | Opslaan of doorsturen, als dat nieuw is | `cd backend && .venv/bin/pytest` |
| 6 | `tools/simulate_device.py` | Hetzelfde gedrag als de firmware | de ronde in "Testen zonder hardware" hieronder |
| 7 | Frontend | Alleen als een scherm de meting toont of het commando bijzonder is; gewone commando's verschijnen vanzelf via `GET /api/v1/contract` | `cd frontend && npm run lint && npm run test` |
| 8 | `docs/onderdelen/koppeling.md`, `docs/onderdelen/firmware.md` | Bijwerken (skill `documentatie`) | `cd backend && .venv/bin/pytest tests/test_docs.py` |

Na stap 8 slaagt `backend/tests/test_contract.py`. Versoepel die test nooit; een falende test betekent dat een kant achterloopt.

## Versie

- **Nieuw en optioneel** (een extra meting, een nieuw commando): `version` blijft gelijk. Oude firmware stuurt het veld niet; de backend moet daar tegen kunnen.
- **Brekend** (veld weg of hernoemd, andere betekenis, ander type): verhoog `version` in alle drie (`messages.json`, `contract.py`, `contract.h`). De backend negeert dan berichten van apparaten met oude firmware tot die geflasht zijn. Meld dat aan de gebruiker, met de apparaten die het raakt.

## Voorbeelden

**Meting erbij** (bijv. `temperature`): telemetrie is een vrij object met getallen, tekst of booleans, dus het contract hoeft alleen de beschrijving te krijgen. In de firmware komt een sensormodule (`src/<sensor>.cpp`, niet blokkerend, met eigen interval). Daarna `contract::Measurement` in `sendTelemetry()` in `main.cpp`, en dezelfde sleutel in de simulator.

**Commando erbij** (bijv. `relay` met `on: bool`):
1. `messages.json` → `commands.relay` met `args` en grenzen.
2. `contract.py` → `CMD_RELAY`, `RelayArgs`, en in `COMMAND_ARGS`.
3. `contract.h` → `CMD_RELAY`; `messages.h` → een veld in `Command`; `messages.cpp` → in `parseCommand` lezen en grenzen controleren; een native test.
4. `commands.cpp` → uitvoeren, en pas daarna `ack` met `ok`. Kan de actie mislukken, stuur dan `ok: false` met een foutcode uit het contract.
5. Simulator: hetzelfde antwoord.

Harde grenzen (bijv. nooit langer dan 10 minuten aan) staan in de firmware, niet alleen in de backend: een verkeerd commando mag het apparaat niet in een onveilige stand brengen.

## BLE-instellen aanzetten

Alleen als het ontwerp erom vraagt (besluit in `.docs/ontwerp/03-hardware-en-koppeling.md`):

1. `firmware/platformio.ini`: haal de `;` weg voor `h2zero/NimBLE-Arduino` en zet `BLE_PROVISIONING=1`.
2. `pio run -e dev && pio run -e prod`. Flash en RAM staan in de uitvoer; met BLE en TLS samen is de app ruim 1,2 MB (app-partitie 6 MB, `firmware/partitions_16MB.csv`).
3. Het apparaat adverteert als `<app>-setup` zolang het niet is ingesteld. Een app of de browser schrijft dezelfde JSON als `tools/provision_device.py` naar de config-characteristic (UUID's in `firmware/src/ble_provisioning.h`); het antwoord komt als notificatie op de status-characteristic.
4. Een instelscherm in de frontend (Web Bluetooth) is een eigen plak: werkt in Chrome en Edge, niet op de iPhone.

## Testen zonder hardware

`tools/simulate_device.py` gedraagt zich als de firmware: het maakt een apparaat aan via de API (of geeft een bestaand apparaat een nieuw wachtwoord), verbindt met een eigen broker-account en stuurt `status`, `info`, telemetrie en logs. Commando's beantwoordt het met een `ack`. Zo test je de hele keten (broker → backend → database → API → `/stream`) zonder ESP32. De tests in `backend/tests/` gebruiken een nep-broker; alleen deze ronde laat zien dat het echt werkt.

**De ronde**, vanuit de projectroot:

1. **Start de omgeving** in de achtergrond: `appcreator dev`. Wacht tot de backend antwoordt (`curl -sf http://localhost:$BACKEND_PORT/api/v1/devices`). Haal `BACKEND_PORT` uit `.env`. Bij de eerste start na een nieuwe broker krijgt de backend zijn beheerrol en verbindt hij één keer opnieuw. Klaar is hij bij `Verbonden met MQTT-broker` in de uitvoer; de tools wachten daar zelf op.
2. **Start de simulator** in de achtergrond: `backend/.venv/bin/python tools/simulate_device.py --device-id sim-test --interval 2`. Gebruik een eigen id, zodat je het apparaat van de gebruiker (`simulator`) niet een nieuw wachtwoord geeft.
3. **Controleer de status:** `GET /api/v1/devices/sim-test` geeft `"online": true` en `"firmware": "sim-0.1.0"`.
4. **Controleer de metingen:** `GET /api/v1/devices/sim-test/telemetry?limit=3` bevat de nieuwe sleutel in `data`.
5. **Controleer een commando:** `POST /api/v1/devices/sim-test/commands` met `{"name": "<commando>", "args": {...}}` geeft 202. Daarna geeft `GET .../commands?limit=1` `"status": "acked"` (of `"failed"` met de verwachte foutcode). Test ook een ongeldige waarde: de API geeft 422, of de simulator weigert met `invalid_args`.
6. **Controleer de uitvoer:** in die van `appcreator dev` staan regels `[sim-test]` met ONLINE, de logs en `commando … uitgevoerd`. In die van de backend staan geen waarschuwingen `Ongeldig …-bericht`.
7. **Ruim op:** stop de simulator, verwijder het testapparaat (`DELETE /api/v1/devices/sim-test`, ook het broker-account gaat dan weg) en stop `appcreator dev`.

Een meting of commando dat de simulator nog niet kent, voeg je eerst daar toe (stap 6 van de volgorde). Houd de simulator gelijk aan de firmware: dezelfde sleutels, dezelfde grenzen, dezelfde foutcodes. Nieuwe sensorwaarden simuleer je met een plausibel verloop, zoals `temperature` in `telemetry_loop`.

**Als het niet werkt:**

| Wat je ziet | Oorzaak |
| :--- | :--- |
| `Backend niet bereikbaar` | `appcreator dev` draait nog niet of is nog aan het opstarten |
| `Backend wacht op de MQTT-broker…` | Normaal bij de eerste start (de backend verbindt één keer opnieuw). Blijft het langer dan 30 seconden, kijk dan in de uitvoer van `appcreator dev` naar `MQTT-broker niet bereikbaar` |
| `502 De broker weigerde de wijziging: … not found` | Het apparaat staat in de database, maar het account niet in de broker. Meestal is het volume `mosquitto_data` weggegooid terwijl de database bleef. Verwijder het apparaat en start de simulator opnieuw |
| De simulator blijft opnieuw verbinden (`Not authorized`) | Iets anders gaf hetzelfde apparaat een nieuw wachtwoord, zoals een tweede simulator met dezelfde `--device-id` of "wachtwoord vernieuwen" in de app. Stop de andere en start deze opnieuw |
| `Ongeldig …-bericht` in de backend | Simulator en `contract.py` lopen uit elkaar, bijvoorbeeld een veld dat ontbreekt of een andere `v` |
| Commando blijft op `sent` | Het apparaat is offline, of de simulator kent het commando niet en logt `Ongeldig commando ontvangen` |
| Beheeraccount geweigerd (`klopt MQTT_ADMIN_PASSWORD`) | `.env` is veranderd nadat de broker zijn data aanmaakte. Zet het oude wachtwoord terug, of verwijder het volume `mosquitto_data` (dan zijn alle accounts van apparaten weg: vraag het de gebruiker eerst) |

## Testen op hardware

Agents compileren en testen native, en mogen via OTA naar het dev-bord uploaden (regels in de skill `esp32-development`, sectie PlatformIO); flashen via USB doet de gebruiker. Sluit af met een korte checklist voor de gebruiker:

1. `appcreator flash` of `appcreator flash --env ota` (en eventueel `tools/provision_device.py`).
2. Wat er in `appcreator dev` moet verschijnen (`[esp32]` bij het opstarten, `[<device_id>]` met de nieuwe meting of het commando).
3. Wat er in de app op het scherm "Apparaat" moet veranderen.
