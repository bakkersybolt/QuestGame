---
onderwerp: Inloggen en sessies
categorie: onderdeel
trefwoorden: [inloggen, uitloggen, wachtwoord, APP_PASSWORD, sessie, cookie, questgame_session, rol, beheerder, speler, require_admin, 401, 403, 429, rem, te veel pogingen, websocket, 4401, 4403, guard, redirect]
code:
  - backend/app/core/security.py
  - backend/app/api/deps.py
  - backend/app/api/v1/endpoints/auth.py
  - backend/app/api/v1/router.py
  - frontend/src/stores/auth.ts
  - frontend/src/router/guard.ts
bijgewerkt: sprint-5
---

# Inloggen en sessies

De app staat achter één wachtwoord (`APP_PASSWORD`), zonder accounts. Waarom: `.docs/ontwerp/05-api-en-toegang.md`. Het instellen ervan staat in [beheer.md](../beheer.md).

## Hoe het werkt

1. `POST /api/v1/auth/login` vergelijkt het wachtwoord met `hmac.compare_digest` en zet bij succes het cookie (204).
2. Rollen: `admin` (wachtwoord) of `player` (code van de communicator, `POST /auth/player-login`, zie [Onboarding](onboarding.md)). In `api/v1/router.py` hangen beheerrouters aan `require_admin` (speler: 403 "Dit mag alleen de beheerder"), spelerrouters (`/player`, `/console`, `/messages`, `/player-map`, `map.svg`) aan `require_auth`; hun endpoints krijgen de speler via `PlayerId` (de beheerder: de ene speler). Zonder geldig cookie: 401 "Log opnieuw in"; een spelercookie van een verdwenen speler ook. Lokaal zonder wachtwoord ben je zonder cookie de beheerder, met de code de speler, en na uitloggen weer de beheerder.
3. `GET /auth/me` geeft nooit 401, maar `{authenticated, auth_enabled, role}`; de frontend kiest daarmee de schermen.
4. WebSockets controleren het cookie zelf: ze accepteren eerst en sluiten dan met **4401** (of **4403** voor een speler op `/devices/stream`). Een weigering vóór `accept` komt in de browser als 1006 aan.
5. De frontend: de guard (`router/guard.ts`) laat een speler alleen `meta.player`-schermen zien en stuurt zonder sessie naar `/start` (spelerscherm) of `/inloggen?redirect=…`. Een 401 van de API of 4401 van een stream roept `goToLogin` aan.

| Cookie | Waarde |
| :--- | :--- |
| Naam | `questgame_session` |
| Inhoud | `<verloopmoment-unix>.<rol>.<player_id>.<hmac-sha256-hex>`; een oud cookie `<verloopmoment>.<hmac>` geldt als `admin` |
| Sleutel | `sha256("questgame-session:" + APP_PASSWORD)`: geen extra geheim nodig |
| Vlaggen | `httpOnly`, `SameSite=Lax`, `path=/`, `Max-Age` 30 dagen, `Secure` als `DEBUG` uit staat |

| Stand | Gedrag |
| :--- | :--- |
| `APP_PASSWORD` gezet | Inloggen aan |
| Leeg en `DEBUG` aan | Inloggen uit: alles open, `/inloggen` stuurt door naar `/`, geen **Uitloggen** in het menu |
| Leeg en `DEBUG` uit | De backend start niet (`check_auth_settings` in `services/play_area_setup.py`) |

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Cookie maken en controleren, de rem | `backend/app/core/security.py` |
| `require_auth`, `require_admin`, `PlayerId`, `websocket_admin`, `websocket_player_id`, `WS_UNAUTHORIZED`, `WS_FORBIDDEN` | `backend/app/api/deps.py` |
| Endpoints | `backend/app/api/v1/endpoints/auth.py` |
| Store en guard | `frontend/src/stores/auth.ts`, `frontend/src/router/guard.ts` |
| Inlogscherm beheerder, speler | `frontend/src/views/LoginView.vue`, `frontend/src/views/player/ConnectView.vue` |
| Inloggen vanuit de tools | `tools/devtools.py` (`app_password()`, `_session`) |

## Beheer en valkuilen

- **Rem:** hooguit 10 mislukte pogingen per minuut, voor alle clients samen en in het geheugen (`LoginThrottle`). Daarna geeft elke poging 429, ook die met het goede wachtwoord. Een rem per IP werkt niet achter Traefik. De code van een communicator heeft een eigen rem per apparaat (`KeyedThrottle`, `player_login_throttle`). Een herstart wist beide.
- Een nieuw wachtwoord maakt elk cookie ongeldig: iedereen moet opnieuw inloggen.
- Een nieuwe route krijgt de beveiliging vanzelf als hij aan een beschermde router hangt; een nieuwe WebSocket moet na `accept()` zelf `websocket_admin` of `websocket_player_id` aanroepen.

## Zie ook

- [Testen](../testen.md) (de fixtures `client`, `anon_client`, `open_client`)
- [Configuratie](../configuratie.md)
