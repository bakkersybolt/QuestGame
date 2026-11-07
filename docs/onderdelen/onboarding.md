---
onderwerp: Onboarding (communicator verbinden, controlescherm)
categorie: onderdeel
trefwoorden: [onboarding, koppelen, speler, code, player-login, rol, controlescherm, console, wachters, meters, opdracht, mode, reset]
code:
  - backend/app/models/player.py
  - backend/app/services/onboarding.py
  - backend/app/services/console.py
  - backend/app/api/v1/endpoints/console.py
  - backend/app/api/v1/endpoints/player.py
  - frontend/src/views/player/
bijgewerkt: sprint-5-fundament
---

# Onboarding

Concept (sprint 5, fase 1): het fundament staat, de tracks vullen dit bestand aan.

## Hoe het werkt

1. Het kind scant de QR-code op de communicator (`/c/<device_id>`) en tikt de code van 4 cijfers (`devices.login_code`).
2. `POST /auth/player-login` zet een spelercookie. De eerste keer koppelt de backend de communicator aan de ene speler (`link_device`): wachters, meters, de eerste opdracht en een bericht, en `devices.mode` wordt `low_energy`.
3. De backend publiceert `mode` retained (`publish_mode`); de communicator verandert van kop en spreekt.
4. Het kind komt op #2 Controlescherm (`GET /console`, live via `/console/stream`).

`POST /player/reset-onboarding` zet alles terug naar het begin. De questcatalogus staat in `backend/app/services/quest_catalog.py`.

## Zie ook

- [Inloggen en sessies](inloggen.md)
- [Koppeling met de hardware](koppeling.md)
