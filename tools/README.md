# Tools voor de hardware

Draai ze met de virtualenv van de backend, vanuit de projectroot. Ze gebruiken het contract van de backend (`backend/app/iot/contract.py`).

| Tool | Waarvoor |
| :--- | :--- |
| `backend/.venv/bin/python tools/simulate_device.py` | Een apparaat zonder hardware: stuurt metingen en logs, en beantwoordt commando's. Kent alle commando's van het contract en volgt `mode` als de firmware: bij de start en bij een wisseling logt hij "🔊 <tekst>". Opties: `--device-id`, `--name`, `--interval`, `--host`, `--port`, `--api`, `--rollback` (meldt een mislukte update) en `--clear-retained` (wist de retained status en info, vóór het verwijderen). |
| `backend/.venv/bin/python tools/watch_device.py firebeetle` | Meekijken op de broker, zonder backend: toont live `log`, `status`, `info`, `ack` en `mode` van een apparaat, één regel per bericht (`--telemetry` ook de telemetrie). `--seconds N` stopt na N s, `--until <tekst>` bij de eerste regel met die tekst (exitcode 0, anders 1). `mode <id> <unlinked\|low_energy\|connected>` publiceert `mode` retained en `cmd <id> <naam> --args '<json>'` stuurt een commando en wacht op de `ack`: die twee omzeilen de backend en zijn database. Gebruikt het beheeraccount uit `.env`. |
| `backend/.venv/bin/python tools/make_phrases.py` | De stem: maakt per zin uit `phrases` in het contract een robot-WAV in `firmware/data/phrases/` (engine `say`, macOS). `--check` meldt ontbrekende WAV's, `--only <sleutel>` maakt één zin. Daarna `cd firmware && pio run -e ota -t uploadfs`. Heeft de backend niet nodig. Zie `docs/onderdelen/stem.md`. |
| `backend/.venv/bin/python tools/provision_device.py --name "Kas links"` | Een ESP32 via USB instellen: wifi, broker en een eigen account. Met `--device-id` stel je een bestaand apparaat opnieuw in. Staat `OTA_PASSWORD` in de `.env` in de projectroot, dan zet hij dat ook op de controller en print hij de regel `OTA_HOST=<id>.local`. |

De simulator en het instelscript hebben de backend nodig (`watch_device.py` alleen de broker) (`appcreator dev`). Staat `APP_PASSWORD` in de omgeving, in `backend/.env` of in de `.env` in de projectroot, dan loggen ze eerst daarmee in en sturen ze het cookie mee; zonder wachtwoord (lokaal met `DEBUG` aan) loggen ze niet in. Flashen gaat met `appcreator flash`. Meer staat in `docs/onderdelen/koppeling.md`.
