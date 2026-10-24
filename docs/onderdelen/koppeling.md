---
onderwerp: Koppeling met de hardware
categorie: onderdeel
trefwoorden: [hardware, esp32, mqtt, mosquitto, broker, apparaat, topic, contract, commando, telemetrie, wachtwoord, simulator, provisioning, websocket]
code:
  - contract/messages.json
  - backend/app/iot/
  - backend/app/api/v1/endpoints/devices.py
  - mosquitto/
  - tools/
bijgewerkt: start
---

# Koppeling met de hardware

De ESP32's en de backend praten alleen via de MQTT-broker Mosquitto, volgens het contract in `contract/messages.json`. Wat de hardware moet doen, staat in het ontwerp (`.docs/ontwerp/`, ronde "Hardware en koppeling").

## Hoe het werkt

| Stap | Wat gebeurt er | Waar |
| :--- | :--- | :--- |
| 1 | Een apparaat aanmaken (app of API) maakt een eigen broker-account met een rol die alleen de eigen topics mag gebruiken | `app/iot/dynsec.py` |
| 2 | Het apparaat krijgt wifi, broker en account via USB of BLE en bewaart ze in zijn flash (NVS) | `tools/provision_device.py`, `firmware/src/serial_console.cpp` |
| 3 | Bij verbinden publiceert het `status` (online) en `info`; valt het weg, dan zet de broker `status` op offline (last will) | `firmware/src/mqtt_link.cpp` |
| 4 | De backend leest alle apparaattopics, slaat metingen en acks op en stuurt elk bericht live naar de frontend | `app/iot/handlers.py`, WebSocket `/api/v1/devices/stream` |
| 5 | Een commando gaat via `POST /api/v1/devices/<id>/commands` naar `devices/<id>/cmd`; het apparaat antwoordt met een ack | `endpoints/devices.py`, `firmware/src/commands.cpp` |

Topics: `devices/<device_id>/<telemetry|status|info|log|ack|cmd>`. Elk bericht heeft het veld `v` (versie van het contract); berichten met een andere versie negeert de backend.

## Lokaal en in productie

| | Lokaal (`appcreator dev`) | Productie |
| :--- | :--- | :--- |
| Broker voor het apparaat | `mqtt://<ip van je laptop>:1885` | `wss://aaronbakker.nl/mqtt` (TLS via Traefik) |
| Broker voor de backend | `localhost:1885` | `mosquitto:1883` in het Docker-netwerk |
| Firmware | `pio run -e dev`: zoekt de broker via mDNS als het IP verandert | `pio run -e prod` |

## Een wijziging in het contract

Altijd met de skill `device-koppeling`: contract, firmware, backend en simulator veranderen samen. `backend/tests/test_contract.py` faalt als ze uit elkaar lopen; `pio test -e native` test de C++-kant.

## Beheer en valkuilen

- Het wachtwoord van een apparaat wordt één keer getoond. Kwijt: **Nieuw wachtwoord** in de app en het apparaat opnieuw instellen.
- Ontwikkelen zonder hardware: `backend/.venv/bin/python tools/simulate_device.py`.
- Metingen ouder dan `TELEMETRY_KEEP_DAYS` dagen worden elk uur opgeruimd.
- Problemen oplossen: zie [beheer.md](../beheer.md#problemen).

## Zie ook

- [Firmware](firmware.md)
- [Configuratie](../configuratie.md)
