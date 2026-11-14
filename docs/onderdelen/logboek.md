---
onderwerp: Continu logboek van de communicator
categorie: onderdeel
trefwoorden: [logboek, continu log, log_chunk, log_chunk_ack, log_sessions, log_chunks, sessie, seq, boot_epoch, bevestiging, ack, dubbel, synchroniseren, Log komt binnen]
code:
  - contract/messages.json
  - backend/app/models/log.py
  - backend/app/services/log_sync.py
  - backend/app/iot/handlers.py
  - backend/tests/fixtures/log_chunks/
  - tools/watch_device.py
bijgewerkt: sprint-6b
---

# Continu logboek van de communicator

De communicator logt zolang hij aanstaat en stuurt het logboek in stukken van hooguit een minuut naar de backend
zodra hij wifi en kloktijd heeft. Waarom zo: het bouwplan van sprint 6, "Besluiten".

## Het stuk (`log_chunk`)

| Veld | Betekenis |
| :--- | :--- |
| `session_id` | 8 hextekens, nieuw bij elke opstart |
| `seq` | Volgnummer binnen de sessie |
| `boot_epoch` | Unix-seconden van de opstart; `null` = een sessie zonder kloktijd |
| `start_ms` | Uptime van de eerste seconde; regel `i` is `boot_epoch + start_ms/1000 + i` |
| `activity`, `steps` | Per seconde: `s`/`w`/`r`/`-` en het aantal stappen |
| `signals` | Elke 10 s: satellieten, thuis-wifi, temperatuur, vocht, batterij, afstand tot het doel |

De grenzen staan in `log_keys` in `contract/messages.json`. `wifi_rssi: null` betekent "gezocht, niet gezien";
ontbreekt hij, dan is er niet gemeten.

## Ontvangen

`handle_log_chunk` in `backend/app/services/log_sync.py`, per geldig stuk:

1. `store_chunk` zoekt of maakt de sessie (`log_sessions`, uniek per apparaat en `session_id`) en slaat de ruwe
   JSON op. Hetzelfde `seq` nog eens = dubbel: niet opnieuw opgeslagen. Een sessie zonder `boot_epoch` krijgt hem
   van het eerste stuk dat hem wel heeft; `started_at` en `last_line_at` volgen uit de stukken.
2. `publish_chunk_ack` op `log_chunk_ack` (QoS 1), ook voor een dubbel stuk. Pas dan wist de communicator het. Zonder
   broker alleen een waarschuwing: het apparaat stuurt na 30 s opnieuw.
3. Een hub-event `{"type":"log_chunk", "session_id", "seq", "seconds", "duplicate"}`.
4. Daarna de [rondjes](rondjes.md) bijwerken. Niet voor een dubbel stuk of een sessie zonder kloktijd: die wordt
   opgeslagen en bevestigd, maar telt niet mee.

Een ongeldig stuk of een onbekend apparaat krijgt geen ack, alleen een waarschuwing in de log.

## Datamodel (migratie `0008_outings`)

| Tabel | Velden |
| :--- | :--- |
| `log_sessions` | `device_pk`, `session_id` (uniek per apparaat), `boot_epoch`, `started_at`, `last_line_at` |
| `log_chunks` | `log_session_id`, `seq` (uniek per sessie), `start_ms`, `payload` (de ruwe JSON), `received_at` |

## Op #2

`GET /console` geeft `sync`: `receiving` is alleen waar zolang een rondje van de gekoppelde communicator `receiving`
is (niet bij elk stuk: thuis stuurt hij elke minuut een stuk). `chunks_pending` telt via `sync_state` dezelfde stukken
als #7.

## Sessies

Een nieuwe sessie met een latere `boot_epoch` sluit de rondjes van oudere sessies van hetzelfde apparaat. Een oude
sessie die later binnenkomt (bijv. zonder tijd) sluit niets.

## Opruimen

`prune_log_chunks` verwijdert elk uur stukken die langer dan `LOG_KEEP_DAYS` dagen geleden binnenkwamen; `0` (standaard sinds sprint 6b) = nooit.
Sessies en rondjes blijven.

## Testen

`backend/tests/fixtures/log_chunks/` met `make_fixtures.py` is de enige bron voor het formaat; `expected.json` zegt
welke rondjes eruit moeten komen (`test_log_sync.py`). Zonder hardware: `tools/simulate_device.py --scenario <naam>`
(zie [Beheer](../beheer.md)). Zonder backend: `tools/watch_device.py watch <id>` en `… ack <id> <sessie> <seq>`. De
kant van de communicator: [Firmware](firmware.md#log-op-flash).
