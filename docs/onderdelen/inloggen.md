---
onderwerp: Inloggen en sessies
categorie: onderdeel
trefwoorden: [inloggen, uitloggen, wachtwoord, APP_PASSWORD, sessie, cookie, questgame_session, require_auth, 401, 429, rem, te veel pogingen, websocket, 4401, guard, redirect]
code:
  - backend/app/core/security.py
  - backend/app/api/deps.py
  - backend/app/api/v1/endpoints/auth.py
  - backend/app/api/v1/router.py
  - frontend/src/stores/auth.ts
  - frontend/src/router/guard.ts
bijgewerkt: sprint-1
---

# Inloggen en sessies

De app staat achter één wachtwoord (`APP_PASSWORD`), zonder accounts. Waarom: `.docs/ontwerp/05-api-en-toegang.md`. Het instellen ervan staat in [beheer.md](../beheer.md).

## Hoe het werkt

1. `POST /api/v1/auth/login` vergelijkt het wachtwoord met `hmac.compare_digest` en zet bij succes het cookie (204).
2. Elke router behalve `health` en `auth` hangt aan `Depends(require_auth)` (`api/v1/router.py`), ook `/contract`. Zonder geldig cookie: 401 "Log opnieuw in".
3. `GET /auth/me` geeft nooit 401, maar `{authenticated, auth_enabled}`; de frontend beslist daarmee of het inlogscherm nodig is.
4. De WebSocket `/devices/stream` controleert het cookie zelf (`websocket_authenticated`): hij accepteert eerst en sluit dan met code **4401**. Een weigering vóór `accept` zou in de browser als 1006 aankomen. `require_auth` laat WebSockets daarom door.
5. De frontend: de guard (`router/guard.ts`) vraagt één keer `auth.check()` en stuurt naar `/inloggen?redirect=…`. Een 401 van de API (`services/api.ts`, `setUnauthorizedHandler`) of 4401 van de stream (`useDeviceStream`, verbindt dan niet opnieuw) roept `goToLogin` aan.

| Cookie | Waarde |
| :--- | :--- |
| Naam | `questgame_session` |
| Inhoud | `<verloopmoment-unix>.<hmac-sha256-hex>` |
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
| `require_auth`, `websocket_authenticated`, `WS_UNAUTHORIZED` | `backend/app/api/deps.py` |
| Endpoints | `backend/app/api/v1/endpoints/auth.py` |
| Store en guard | `frontend/src/stores/auth.ts`, `frontend/src/router/guard.ts` |
| Inlogscherm | `frontend/src/views/LoginView.vue` |
| Inloggen vanuit de tools | `tools/devtools.py` (`app_password()`, `_session`) |

## Beheer en valkuilen

- **Rem:** hooguit 10 mislukte pogingen per minuut, voor alle clients samen en in het geheugen (`LoginThrottle`). Daarna geeft elke poging 429, ook die met het goede wachtwoord. Een rem per IP werkt niet achter Traefik. Een herstart wist de rem.
- Een nieuw wachtwoord maakt elk cookie ongeldig: iedereen moet opnieuw inloggen.
- Een nieuwe route krijgt de beveiliging vanzelf als hij aan een beschermde router hangt; een nieuwe WebSocket moet zelf `websocket_authenticated` aanroepen.

## Zie ook

- [Testen](../testen.md) (de fixtures `client`, `anon_client`, `open_client`)
- [Configuratie](../configuratie.md)
