# Tools voor de hardware

Draai ze met de virtualenv van de backend, vanuit de projectroot. Ze gebruiken het contract van de backend (`backend/app/iot/contract.py`).

| Tool | Waarvoor |
| :--- | :--- |
| `backend/.venv/bin/python tools/simulate_device.py` | Een apparaat zonder hardware: stuurt metingen en logs, en beantwoordt commando's. Kent alle commando's van het contract en volgt `mode` als de firmware: bij de start en bij een wisseling logt hij "🔊 <tekst>". Opties: `--device-id`, `--name`, `--interval`, `--host`, `--port`, `--api`, `--rollback` (meldt een mislukte update) en `--clear-retained` (wist de retained status en info, vóór het verwijderen). `signal` bevestigt hij direct met de logregel "Signaal contact: flitst 4× lavendel"; een commando-id dat hij al kent (de laatste 8) krijgt alleen zijn eerste ack opnieuw. Met `--scenario` speelt hij een middag na als logstukken: zie "Scenario's" hieronder. |
| `backend/.venv/bin/python tools/watch_device.py firebeetle` | Meekijken op de broker, zonder backend: toont live `log`, `status`, `info`, `ack`, `mode`, `compass`, `log_chunk` (compact: sessie, seq, seconden, aantal `r`, signalen) en `log_chunk_ack` van een apparaat, één regel per bericht (`--telemetry` ook de telemetrie). `--seconds N` stopt na N s, `--until <tekst>` bij de eerste regel met die tekst (exitcode 0, anders 1). `mode <id> <unlinked\|low_energy\|connected>` publiceert `mode` retained, `compass <id> off\|north` of `compass <id> target --lat <graden> --lon <graden> --radius <m>` publiceert het kompas retained, `cmd <id> <naam> --args '<json>'` stuurt een commando en wacht op de `ack`, `signal <id> --color wind` laat de kop 4× flitsen (het commando `signal`, `pattern` `contact`) en `ack <id> <sessie> <seq>` bevestigt één logstuk (het apparaat wist het dan, ook als de backend het niet opsloeg): die omzeilen de backend en zijn database. Gebruikt het beheeraccount uit `.env`. |
| `backend/.venv/bin/python tools/compass_axes.py firebeetle` | Meet hoe het kompas (LIS3MDL) t.o.v. de versnellingsmeter zit: neemt de live-stream 60 s op (`--seconds`, 10 Hz, firmware 0.6.2 of nieuwer) terwijl je de communicator langzaam ronddraait en in alle richtingen kantelt, en probeert de 24 draaiingen van de assen. Print een rangorde, de regel `MAG_AXES` voor `firmware/src/pins.h`, en waarom er geen uitkomst is (te weinig bewogen, kalibratie twijfelachtig). `--save <bestand>` bewaart de opname, `--input <bestand>` analyseert hem opnieuw. Alleen de broker en het beheeraccount uit `.env` nodig. |
| `backend/.venv/bin/python tools/make_phrases.py` | De stem: maakt per zin uit `phrases` in het contract een robot-WAV in `firmware/data/phrases/` (engine `say`, macOS). `--check` meldt ontbrekende WAV's, `--only <sleutel>` maakt één zin. Daarna `cd firmware && pio run -e ota -t uploadfs`. Heeft de backend niet nodig. Zie `docs/onderdelen/stem.md`. |
| `backend/.venv/bin/python tools/api_snapshot.py tools/snapshots/compass.json --base-url http://localhost:8204/api/v1 --compare frontend/src/test/fixtures/compass.ts` | Fixturecontrole in de integratiefase: draait een scenario (JSON in `tools/snapshots/`: `vars`, `setup`, `requests`, `teardown`; per stap `method`, `path`, `body`, `role` admin/player/anon, `expect`, `save`, `fixture`) tegen een draaiende **test**backend, schrijft per verzoek status en antwoord naar `--out` (standaard een tijdelijke map) en vergelijkt met `--compare` (`.ts` via vite-node, of JSON) sleutels en types met de fixture uit `fixture`. Exitcode 0 als alles klopt, anders 1. De setup maakt een apparaat aan, dus de broker moet draaien; anders `--no-setup --var device=<id> --var place_id=<id>`. Wachtwoord uit `APP_PASSWORD`; geheimen worden `***`. Niet tegen je ontwikkeldatabase: de setup zet een speelveld. |
| `backend/.venv/bin/python tools/provision_device.py --name "Kas links"` | Een ESP32 via USB instellen: wifi, broker en een eigen account. Met `--device-id` stel je een bestaand apparaat opnieuw in. Staat `OTA_PASSWORD` in de `.env` in de projectroot, dan zet hij dat ook op de controller en print hij de regel `OTA_HOST=<id>.local`. |

De simulator en het instelscript hebben de backend nodig (`watch_device.py` alleen de broker) (`appcreator dev`). Staat `APP_PASSWORD` in de omgeving, in `backend/.env` of in de `.env` in de projectroot, dan loggen ze eerst daarmee in en sturen ze het cookie mee; zonder wachtwoord (lokaal met `DEBUG` aan) loggen ze niet in. Flashen gaat met `appcreator flash`. Meer staat in `docs/onderdelen/koppeling.md`.

## Scenario's (continu log)

`simulate_device.py --scenario <naam>` speelt een middag na als `log_chunk`s, zoals de communicator die na thuiskomst verstuurt. De stukken komen uit de generator van de testdata (`backend/tests/fixtures/log_chunks/make_fixtures.py`), de scenario's staan in `tools/sim_scenarios.py`. Elke stap krijgt een nieuwe `session_id` en tijden in het verleden: het log eindigt hooguit een minuut vóór het moment dat de stap begint, verschoven in hele minuten zodat de klokminuten van de fixture blijven (`--fixture-times` houdt de sessie en tijden van de fixture).

| Scenario | Wat hij stuurt |
| :--- | :--- |
| `full` | `afternoon.json`: 12 min buiten, 3 renstukken van 22 s (eerste opdracht gehaald) |
| `partial` | `partial.json`: 2 van de 3 renstukken (deels gehaald, 25%) |
| `first_contact_series` | Vijf stappen na elkaar: `partial`, `one_run` (1 renstuk, 35%: eerste contact), daarna de reeks: 11 min buiten, 40 s stilstaan, 4 renstukken van 22 s (100%) |
| `go_to_place` | `go_to_place.json`: tot 6 m van de plek (straal 10) |
| `no_time` | `no_time.json`: `boot_epoch` null; opgeslagen en bevestigd, geen rondje |

- **Stappen:** de volgende stap begint pas als alle stukken van de vorige bevestigd zijn, plus `--step-pause` (3 s), zodat de backend het rondje heeft beoordeeld en de volgende opdracht klaarzet. `--step N` speelt alleen stap N.
- **Tempo:** `--speed` = logminuten per echte minuut (standaard 60: één stuk per seconde; `0` = alles meteen).
- **Versturen:** hooguit 4 stukken onbevestigd vooruit; zonder `log_chunk_ack` gaat een stuk na 30 s opnieuw (gedeeld door `--speed`, minimaal 1 s; of `--resend-after`). Een dubbele ack negeert hij.
- **Verbinding weg:** `--drop-after N` stopt na N verstuurde stukken. De onbevestigde stukken (ook de rest van de stap) staan in `--log-store` (standaard `questgame-sim-<id>-log.json` in de tijdelijke map); de volgende start stuurt ze eerst. `--clear-log` gooit ze weg.
- **Klaar:** `--exit-when-done` stopt met exitcode 0 zodra alles bevestigd is ("Scenario klaar: alle stukken bevestigd.").

Zonder backend die bevestigt (bijv. alleen de broker) bevestig je met de hand: `watch_device.py ack <id> <sessie> <seq>`.
