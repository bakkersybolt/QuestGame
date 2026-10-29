---
aangemaakt: 2026-10-29
bron: agent
prioriteit: laag
bestanden:
  - frontend/playwright.config.ts
  - frontend/e2e/support/simulator.ts
  - docker-compose.yml
---

# E2E een eigen broker geven

## Wat

Laat `npm run test:e2e` een eigen Mosquitto gebruiken in plaats van de gedeelde lokale broker op 1885. Bijvoorbeeld
een tweede service in `docker-compose.yml` (profiel `e2e`, eigen poort uit het e2e-blok, eigen volume met een
eigen `dynamic-security.json`) die `playwright.config.ts` start en weer stopt, met `MQTT_PORT` voor de e2e-backend
en `--port` voor de simulator.

## Waarom

`devices-live.spec.ts` (sprint 4, fase 3) start de simulator als apparaat `e2e-sim` op de gedeelde broker. De
dev-backend van de gebruiker (8200) ziet die berichten ook en logt bij elk bericht "Bericht van onbekend apparaat
'e2e-sim' … genegeerd". Omgekeerd ziet de e2e-backend de echte controller (`firebeetle`). De spec ruimt na afloop
op (retained `status`/`info` leeg, account weg), maar breekt een run hard af, dan blijven die staan tot de
volgende run. Een apart topic-prefix zou het contract (`devices/<id>/<kind>`) en de firmware raken; een eigen
broker niet.

## Aanpak

- Compose-service `mosquitto-e2e` met dezelfde image en `entrypoint.sh`, een tijdelijk volume en een vast
  e2e-beheerwachtwoord (alleen lokaal).
- `playwright.config.ts`: een extra `webServer` of `globalSetup` die hem start en wacht tot de poort open is.
