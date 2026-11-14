---
onderwerp: Test-modus (spelen zonder communicator)
categorie: onderdeel
trefwoorden: [test-modus, testen, simulator, zonder hardware, drawer, test-communicator, rondje naspelen, scenario, offline, ?test=1, debug]
code:
  - backend/app/testmode/communicator.py
  - backend/app/api/v1/endpoints/test_mode.py
  - backend/app/schemas/test_mode.py
  - frontend/src/components/testmode/TestModeDrawer.vue
  - frontend/src/stores/testMode.ts
  - frontend/src/services/testMode.ts
bijgewerkt: test-modus
---

# Test-modus

Met de test-modus speel je de game in de browser zonder fysieke communicator. Rechts naast de game staat een paneel waarin je zelf bepaalt wat de communicator doet. De game reageert daarop zoals op een echt apparaat.

## Alleen lokaal

- De backend koppelt `/api/v1/test-mode` alleen met `DEBUG=true` (`app/api/v1/router.py`). In productie staat `DEBUG=false` (`deploy/app.env`), dus daar bestaan de routes niet.
- Het paneel zit alleen in `npm run dev` (`import.meta.env.DEV`), en alleen voor de beheerder.
- De reden: de PoC heeft één speler. Een testapparaat in productie zou het echte spel van het kind veranderen.

## Openen

- Klik rechtsonder op **Test-modus**, of open een adres met `?test=1` (sluiten: `?test=0`).
- De browser onthoudt of het paneel open staat.

## Hoe het werkt

- De backend draait één **test-communicator** (`test-communicator`) in zijn eigen proces. Het is de `Simulator` uit `tools/simulate_device.py`, met een eigen broker-account, dus precies zoals een echt apparaat.
- Alles gaat door de normale keten: broker → `iot/handlers.py` → `log_sync` → rondje beoordelen → `/console/stream` → de game. Er is geen kortere route; daardoor test je echt wat er gebeurt.
- `tools/` zit niet in de productie-image; zonder die map geeft de test-modus 503.
- Het wachtwoord van het testaccount staat alleen in het geheugen. Na een herstart van de backend krijgt het account bij **Aanmaken en aanzetten** een nieuw wachtwoord.

| Blok in het paneel | Wat het doet | Endpoint |
| :--- | :--- | :--- |
| Communicator | Aanmaken en aanzetten (account, code, verbinden), aan of uit (status `online`/`offline`), koppelen aan de speler (zoals de eerste login met de code), opnieuw beginnen (`POST /player/reset-onboarding`) | `POST /test-mode/device`, `/connect`, `/disconnect`, `/link` |
| Rondje buiten | Een middag loggen: 2 min binnen, N min buiten (echt buiten of bij de deur) met sprints, daarna zoveel binnenminuten als de spelinstelling `outing_close_indoor_minutes`. De tijden eindigen nu | `POST /test-mode/outing` |
| Snelheid | Logminuten per seconde: Direct (0), Snel (60), Traag (6), Echt (1). Kies Traag om "Log komt binnen…" te zien | `PUT /test-mode/speed` |
| Scenario | De scenario's van `tools/sim_scenarios.py` (`partial`, `first_contact_series`, …), helemaal of één stap | `GET /test-mode/scenarios`, `POST /test-mode/scenario` |
| Log | Wat nog gelogd moet worden, wat onbevestigd is, en de stand van het spel. **Log weggooien** stopt een scenario | `GET /test-mode`, `DELETE /test-mode/log` |
| Berichten | De ruwe berichten van en naar de test-communicator (uit het berichtenlogboek, zie [Debug-logboek](debug-logboek.md)) | `/devices/stream` (`raw`) |

## Offline loggen

Net als de echte communicator logt de simulator door als hij uit staat. Een rondje dat je logt terwijl hij uit staat, blijft bewaard en gaat mee bij het volgende **Aanzetten**. Zo test je de stroom "wachten → log komt binnen → beoordeeld".

## Testen

`backend/tests/test_test_mode.py` test:

- de zelfgemaakte rondjes: aantal minuten, sprints, contract, en dat ze door de echte logverwerking tot een beoordeeld rondje komen;
- de endpoints;
- dat een speler het niet mag (403);
- de 503 zonder `tools/`.

`frontend/src/stores/__tests__/testMode.spec.ts` test wie het paneel ziet.
