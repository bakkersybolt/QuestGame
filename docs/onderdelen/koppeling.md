---
onderwerp: Koppeling met de hardware
categorie: onderdeel
trefwoorden: [debug, log_chunk, log_chunk_ack, logboek, signal, storage_full, scenario, mode, compass, kompas, calibrate_compass, align_ring, play_phrase, hardware, esp32, mqtt, mosquitto, broker, apparaat, topic, contract, commando, telemetrie, live, ping, acl, wachtwoord, simulator, provisioning, websocket, onderdelen, components, sensor]
code:
  - contract/messages.json
  - backend/app/iot/
  - backend/app/api/v1/endpoints/devices.py
  - mosquitto/
  - tools/
bijgewerkt: sprint-6b
---

# Koppeling met de hardware

De ESP32's en de backend praten alleen via de MQTT-broker Mosquitto, volgens het contract in `contract/messages.json`. Wat de hardware moet doen, staat in het ontwerp (`.docs/ontwerp/`, ronde "Hardware en koppeling").

## Hoe het werkt

| Stap | Wat gebeurt er | Waar |
| :--- | :--- | :--- |
| 1 | Een apparaat aanmaken (app of API) maakt een eigen broker-account met een rol die alleen de eigen topics mag gebruiken | `app/iot/dynsec.py` |
| 2 | Het apparaat krijgt wifi, broker en account via USB en bewaart ze in zijn flash (NVS) | `tools/provision_device.py`, `firmware/src/serial_console.cpp` |
| 3 | Bij verbinden publiceert het `status` (online) en `info`; valt het weg, dan zet de broker `status` op offline (last will) | `firmware/src/mqtt_link.cpp` |
| 4 | De backend leest alle apparaattopics, slaat metingen, `info` en acks op en stuurt elk bericht live naar de frontend | `app/iot/handlers.py`, WebSocket `/api/v1/devices/stream` |
| 5 | Een commando gaat via `POST /api/v1/devices/<id>/commands` naar `devices/<id>/cmd`; het apparaat antwoordt met een ack | `endpoints/devices.py`, `firmware/src/commands.cpp` |

Topics: `devices/<device_id>/<telemetry|status|info|log|ack|live|components|cmd|mode|compass|diag|log_chunk|log_chunk_ack>`. Elk bericht heeft het veld `v` (versie van het contract); berichten met een andere versie negeert de backend.

## Commando's en wat de backend bewaart

| Bericht of commando | Wat de backend doet |
| :--- | :--- |
| `telemetry` (elke 10 s) | opslaan, `last_seen_at` bijwerken, doorsturen |
| `live` (topic, QoS 0) | alleen doorsturen als event `{type: "live", device_id, at, uptime_ms, data}`; geen database, ook geen `last_seen_at` |
| `info` | `firmware`, `board`, `ip` en `reset_reason` opslaan zoals in het laatste bericht (ontbreekt een veld, dan wordt het leeg) |
| `ping` (geen args) | het apparaat acked meteen; `latency_ms` in `GET /devices/<id>/commands` = `acked_at - created_at` |
| `live` (`seconds` 0–300, standaard 60, `0` stopt; `rate_hz` 1–10, standaard 5) | buiten de grenzen: 422; het apparaat stopt zelf na `seconds` |
| `blink` (`times` 1–20) | doorsturen naar het apparaat |
| `components` (retained) | `components` en `components_at` van het apparaat vervangen door het laatste bericht, doorsturen als event `{type: "components", components}` |
| `test_led_ring` (`seconds` 1–10), `test_speaker` (`seconds` 1–3) | doorsturen; start de speaker niet, dan `sensor_unavailable` |
| `test_gps` (`minutes` 0–60, standaard 15, `0` stopt) | doorsturen; de uitslag komt later in `components` (`detail` van `gps`) |
| `diag` (`component` `gps` of `microphone`, `seconds` 0–600, standaard 120, `0` stopt) | doorsturen; het apparaat stuurt elke seconde een bericht op `diag` |
| `diag` (topic, QoS 0) | alleen doorsturen als event `{type: "diag", component, uptime_ms, data}` en in het berichtenlogboek; geen database |
| `mode` (backend → apparaat, retained, QoS 1) | `devices.mode` (`unlinked`, `low_energy`, `connected`) publiceren met `publish_mode` na koppelen, ontkoppelen, reset, een nieuw apparaat en elke brokerverbinding; het apparaat logt `mode=<waarde>`, zet de kop en spreekt bij een wisseling (zie [Onboarding](onboarding.md)) |
| `compass` (backend → apparaat, retained, QoS 1) | `off`, `north` of `target` met het doel, gepubliceerd met `publish_compass`; zie [Kompas](kompas.md) |
| `calibrate_compass` (`seconds` 10–60, standaard 20), `align_ring` (`step` `start`/`confirm`/`cancel`) | doorsturen; zonder kompas `sensor_unavailable`, `confirm`/`cancel` zonder `start` `invalid_args`. De uitkomst komt als logregel en in `detail` van `compass` |
| `log_chunk` (apparaat → backend, QoS 1) | een minuut van het continue log: opslaan, bevestigen en de rondjes bijwerken; zie [Logboek](logboek.md) en [Rondjes](rondjes.md) |
| `log_chunk_ack` (backend → apparaat, QoS 1, niet retained) | `{v, session_id, seq}` per opgeslagen of al bekend stuk; pas dan wist de communicator het |
| `signal` (`pattern` `contact`, `color` `fire`/`wind`/`ice`/`water`) | de backend stuurt hem zelf bij het eerste contact, alleen naar een online communicator (`send_device_command` in `app/services/device_commands.py`); de kop flitst 4× in die kleur. Onbekend patroon of kleur: `invalid_args` |
| Foutcode `storage_full` | geen fout in een ack: het log op flash is vol. Het apparaat zet in `components` `storage` op `error` met `detail` "storage_full: …" en stuurt een logregel |
| `play_phrase` (`phrase` uit `phrases`) | doorsturen; onbekende zin `invalid_args`, zin zonder WAV `not_found` (zie [Stem](stem.md)). De backend stuurt hem zelf niet |

De sleutels van de sensorwaarden in de telemetrie (`temp_c`, `battery_pct`, `gps_sats`, …) staan onder `measurements` in het contract.

Elk bericht komt ook ruw in een logboek voor de tab **Debug**: zie [Berichtenlogboek](debug-logboek.md).

Een herhaald commando-id (de laatste 8) voert het apparaat niet opnieuw uit; het stuurt alleen de eerdere ack.

Na elke (her)verbinding met de broker vult de backend de rol van elk bestaand apparaat aan met de rechten voor alle topics uit het contract (`sync_device_roles` in `app/iot/service.py`). Zo mag een apparaat dat vóór een nieuw topic is aangemaakt, er ook op publiceren. Daarna publiceert ze de `mode` en het `compass` van elk apparaat opnieuw.

## Lokaal en in productie

| | Lokaal (`appcreator dev`) | Productie |
| :--- | :--- | :--- |
| Broker voor het apparaat | `mqtt://<ip van je laptop>:1885` | `wss://aaronbakker.nl/mqtt` (TLS via Traefik) |
| Broker voor de backend | `localhost:1885` | `mosquitto:1883` in het Docker-netwerk |
| Firmware | `pio run -e dev`: zoekt de broker via mDNS als het IP verandert | `pio run -e prod` |

## Een wijziging in het contract

Altijd met de skill `device-koppeling`: contract, firmware, backend en simulator veranderen samen. `backend/tests/test_contract.py` faalt als ze uit elkaar lopen; `pio test -e native` test de C++-kant.

## Beheer en valkuilen

- Het wachtwoord van een apparaat wordt één keer getoond. Kwijt: **Nieuw wachtwoord** in de app en het apparaat opnieuw instellen. Het oude wachtwoord werkt meteen niet meer: tot het nieuwe instellen blijft het apparaat offline.
- Ontwikkelen zonder hardware: `backend/.venv/bin/python tools/simulate_device.py`. Hij kent alle commando's, volgt `mode` en `compass` en logt "🔊 <tekst>" waar de communicator zou spreken, en meldt de onderdelen zoals de testset op 2026-11-03 (camera en microSD niet gevonden); met `--rollback` meldt hij `reset_reason: ota_rollback`, en met `--scenario` speelt hij een middag na als logstukken (zie [Beheer](../beheer.md)). Een gesimuleerd apparaat opruimen: eerst `--device-id <id> --clear-retained` (wist de retained `status`, `info` en `components` op de broker), dan verwijderen in de app.
- Metingen ouder dan `TELEMETRY_KEEP_DAYS` dagen worden elk uur opgeruimd; `0` (standaard) = nooit.
- Problemen oplossen: zie [beheer.md](../beheer.md#problemen).

## Zie ook

- [Firmware](firmware.md)
- [Berichtenlogboek](debug-logboek.md)
- [Kompas op de led-ring](kompas.md)
- [Logboek](logboek.md)
- [Configuratie](../configuratie.md)
