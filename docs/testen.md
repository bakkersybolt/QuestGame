---
onderwerp: Testen
categorie: testen
trefwoorden: [testen, tests, pytest, vitest, lint, ruff, controles, documentatiecontrole, pre-commit, mock_http, offline, fixtures, client, anon_client, open_client, design-guard, flowtest, e2e, playwright, simulator, broker, flows, E2E_FRONTEND_ONLY, player_client, rollen, make_phrases, compass, compass_axes, test_compass, api_snapshot, fixturecontrole, integratiefase, weather_offline, open-meteo, log_chunks, expected.json, scenario, outings, flows-last, FakeWebSocket, unovis]
code:
  - backend/tests/
  - frontend/src/**/__tests__/
bijgewerkt: sprint-6
---

# Testen

Hoe je tests schrijft staat in de skill `test-engineer`. Hier: wat er is en hoe je het draait.

## Hoe het werkt

| Controle | Commando |
| :--- | :--- |
| Backend-tests | `cd backend && .venv/bin/pytest` |
| Backend-lint | `cd backend && .venv/bin/ruff check . && .venv/bin/ruff format --check .` |
| Frontend-tests | `cd frontend && npm run test` |
| Frontend-lint en types | `cd frontend && npm run lint && npm run build` |
| End-to-end (Playwright, Chrome) | `cd frontend && npm run test:e2e`: start zelf een backend op 8210 (SQLite, `EXTERNAL_FIXTURES_DIR`) en Vite op 5310; tegels gemockt in `e2e/support/mocks.ts`, kaarthelpers (Leaflet, Geoman) in `e2e/support/map.ts`. `devices-live.spec.ts` heeft de lokale broker nodig (`docker compose up -d mosquitto`): `e2e/support/simulator.ts` start de simulator als apparaat `e2e-sim` en ruimt hem na afloop op (retained berichten, account). `compass.spec.ts` (kaart Kompas met de simulator) en `outings.spec.ts` (rondjes met simulatorscenario's: deels gehaald, eerste contact, opnieuw berekenen) draaien in het project `flows`, `onboarding.spec.ts` (stroom D met simulator `e2e-onboarding`) als laatste in `flows-last`, omdat ze gedeelde staat achterlaten; los: `npx playwright test --project=flows --no-deps`. Zonder backend en broker: `E2E_FRONTEND_ONLY=1 npx playwright test` (alleen `player-screens.spec.ts`, alles gemockt) |
| Migraties op Postgres | `TEST_DATABASE_URL=…/questgame_<naam>_test .venv/bin/pytest tests/test_migrations.py`, of zet `TEST_DATABASE_URL` in `backend/.env`: dan draaien ze ook in de pre-commit-hook |
| Alleen de documentatie | `cd backend && .venv/bin/pytest tests/test_docs.py` |
| Contract firmware ↔ backend | `cd backend && .venv/bin/pytest tests/test_contract.py` |
| Firmware compileren | `cd firmware && pio run -e dev && pio run -e prod` |
| Firmware-logica op de laptop | `cd firmware && pio test -e native` (o.a. `test_compass`: koers, kantelen, filter, uitlijnen, ringpatronen; `test_activity`; `test_log_format` tegen `afternoon.json`) |
| Fixtures tegen de echte API | `backend/.venv/bin/python tools/api_snapshot.py tools/snapshots/<scenario>.json --base-url <testbackend>/api/v1 --compare frontend/src/test/fixtures/<bestand>.ts`: in de integratiefase van een sprint. Draait een scenario tegen een testbackend (eigen database, broker aan) en meldt per fixture welke sleutels of types afwijken; exitcode 1 bij een verschil. Zie `tools/README.md` |
| Tools | `backend/.venv/bin/ruff check tools && backend/.venv/bin/ruff format --check tools`; de simulator, `provision_device.py`, `make_phrases.py` (met een nep-engine), `watch_device.py`, `compass_axes.py` en `api_snapshot.py` worden getest in `backend/tests/test_simulator.py`, `test_provision_device.py`, `test_make_phrases.py`, `test_watch_device.py`, `test_compass_axes.py` en `test_api_snapshot.py` (scenario in-process, nep-broker) |

## Backend-fixtures

`backend/tests/conftest.py` gebruikt SQLite in het geheugen; scenario's bouw je met `backend/tests/factories.py` (`make_play_area`, `make_place`, `make_player`, `make_device`, `make_linked_player`, `make_log_session`, `make_outing`, `log_chunk_payload`, `load_log_chunks`, `SQUARE_UTRECHT`, `OVERPASS_SAMPLE`, `NOMINATIM_SAMPLE`).

| Fixture | Wat |
| :--- | :--- |
| `auth_on` (autouse) | Inloggen aan met een testwachtwoord, `DEBUG` aan en een lege inlogrem |
| `mock_http` (autouse) | PDOK, Nominatim en Overpass op een `httpx.MockTransport`. Zonder handler faalt elk verzoek, dus geen test gaat online. `mock_http(handler)` zet een antwoord en geeft de lijst met verzoeken terug |
| `weather_offline` (autouse) | Open-Meteo antwoordt 503: de buiten-score rekent zonder weer. Een test die weer wil, zet zelf `weather_client.transport` |
| `client` | Ingelogde client (doet `POST /auth/login`) |
| `anon_client` | Client zonder cookie, voor de 401-gevallen |
| `open_client` | Inloggen uit (`APP_PASSWORD` leeg, `DEBUG` aan) |
| `player_client` | Client met een spelercookie; `player_cookie(player_id)` maakt er zelf een |
| `iot` | Nep-broker die elke publish onthoudt, bijv. om te zien dat `mode` retained is verstuurd |

`tests/test_flow_play_area.py` doorloopt stroom A van inloggen tot uitloggen. De foutcodes per endpoint staan in de `test_contract_*.py`-bestanden, de rollen in `test_roles.py`. Een frontendtest mockt de API via `frontend/src/test/api.ts` met de fixtures uit `frontend/src/test/fixtures/`; voor de spelerschermen is er een fixture per schermstand in `fixtures/console.ts` (`consoleFirstQuest`, `consoleOnTheWay`, `consoleWaiting`, `consoleNotLinked`, `playerMapReady`, …).

## Voorbeeldlog

`backend/tests/fixtures/log_chunks/` (`afternoon`, `partial`, `one_run`, `go_to_place`, `no_time`) is de enige bron voor het formaat van een logstuk. `make_fixtures.py` maakt ze, `expected.json` zegt welke rondjes eruit moeten komen; `test_log_chunk_fixtures.py` rekent dat na. De simulatorscenario's en de native firmwaretest gebruiken dezelfde stukken. In de frontend: `fixtures/outings.ts`, `FakeWebSocket.emit` met een `OutingEvent` en de unovis-stub (`vi.mock('@unovis/vue', () => import('@/test/unovisStub'))`).

## Stijlbewaking

`frontend/src/test/__tests__/design-guard.spec.ts` (in `npm run test`) leest de regels uit `frontend/design-guard.json` en weigert vaste kleuren in componenten. Zie [Uitstraling en navigatie](onderdelen/uitstraling-en-navigatie.md).

## Documentatiecontroles

De documentatie wordt getest zoals code; een sprint is niet af als deze controles falen.

- `backend/tests/test_docs.py`: elke instelling staat in [configuratie.md](configuratie.md), geen bestand in `docs/` is langer dan 400 woorden, links en ankers werken, en elk bestand staat in de index.
- `frontend/src/content/help/__tests__/docs.spec.ts`: elke route heeft `meta.help` naar een bestaand hulpartikel, de frontmatter klopt, geen artikel is langer dan 250 woorden en links werken.
- De pre-commit-hook (`.githooks/pre-commit`) draait ze vanzelf als je documentatie commit.

## Zie ook

- [Lokaal ontwikkelen](lokaal-ontwikkelen.md)
