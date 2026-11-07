---
onderwerp: Continu logboek van de communicator
categorie: onderdeel
trefwoorden: [logboek, log_chunk, log_chunk_ack, logstuk, sessie, session_id, seq, boot_epoch, activity, signals, bevestiging, littlefs, storage_full]
code:
  - contract/messages.json
  - backend/app/iot/contract.py
  - backend/app/models/log.py
  - backend/tests/fixtures/log_chunks/
  - tools/watch_device.py
bijgewerkt: sprint-6
---

# Continu logboek van de communicator

> Stub uit het fundament van sprint 6. Track A vult dit aan met het opslaan, bevestigen en opruimen.

De communicator logt zolang hij aanstaat en stuurt het logboek in stukken van hooguit een minuut naar de backend
zodra hij wifi en kloktijd heeft. Waarom zo: het bouwplan van sprint 6, "Besluiten".

## Het stuk (`log_chunk`)

| Veld | Betekenis |
| :--- | :--- |
| `session_id` | 8 hextekens, nieuw bij elke opstart |
| `seq` | Volgnummer binnen de sessie |
| `boot_epoch` | Unix-seconden van de opstart; `null` = een sessie zonder kloktijd (telt niet mee) |
| `start_ms` | Uptime van de eerste seconde; regel `i` is `boot_epoch + start_ms/1000 + i` |
| `activity`, `steps` | Per seconde: `s`/`w`/`r`/`-` en het aantal stappen |
| `signals` | Elke 10 s: satellieten, thuis-wifi, temperatuur, vocht, batterij, afstand tot het doel |

De grenzen per sleutel staan in `log_keys` in `contract/messages.json`. `wifi_rssi: null` betekent "gezocht, niet
gezien"; ontbreekt hij, dan is er niet gemeten.

## Bevestigen

De backend bevestigt elk opgeslagen of al bekend stuk op `log_chunk_ack`. Pas dan wist de communicator het. Hij
stuurt hooguit 4 stukken onbevestigd vooruit en stuurt na 30 s opnieuw. Testen zonder backend:
`tools/watch_device.py watch <id>` en `… ack <id> <sessie> <seq>`.

## Testdata

`backend/tests/fixtures/log_chunks/` met de generator `make_fixtures.py` is de enige bron voor het formaat in de
tests; `expected.json` zegt welke rondjes eruit moeten komen.
