# Sprint 1 – fase 1: Fundament (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder
"Stand na fase 1".

- **Modus:** sequentieel (één fase-agent in de hoofdmap)
- **Periode:** 2026-10-24, ca. 50 minuten (agent)
- **Resultaat:** klaar

## Agents

### Fase-agent

- **Branch:** `sprint/1-basis-speelveld`
- **Gebouwd:** auth met één wachtwoord en een sessiecookie (`core/security.py`, `endpoints/auth.py`,
  `require_auth`, WebSocket 4401), modellen `PlayArea`/`Place`, schema's, zeven `/play-area`-stubs,
  `ensure_play_area` en de startcontrole, `devtools.py` met inloggen; in de frontend de afhankelijkheden, acht
  shadcn-componenten, `stores/auth.ts`, `router/guard.ts`, de 401-afhandeling in `api.ts`, `useDeviceStream` (4401),
  de routes en stubschermen, types, fixtures en hulpconcepten. Details in "Stand na fase 1".
- **Tests toegevoegd:** `test_auth.py` (30), `test_contract_play_area.py` (17), `test_play_area_setup.py` (4),
  `test_devtools.py` (4), `factories.py`; frontend `auth.spec.ts` (6), `guard.spec.ts` (7), `api.spec.ts` (5),
  `useDeviceStream.spec.ts` (+1).
- **Controles:** `pytest` 107 passed (1 bestaande waarschuwing), `ruff check`/`ruff format --check` groen;
  `npm run lint`, `npm run build` groen, `npm run test` 121 passed. Laatste volledige run op `26d11ef`.
- **Commits:** `9e52421` auth, `52ef455` play-area modellen/schema's/stubs, `d0b1d5d` tools, `80ea88e` frontend-
  afhankelijkheden, `fbd061a` shadcn, `3ae32c9` boundary als SQL NULL + types, `61bda73` auth-store/guard/401,
  `26d11ef` routes en stubschermen. `9e52421` en `61bda73` zijn op zichzelf niet groen (ze verwijzen naar bestanden
  uit de volgende commit).
- **Afwijkingen van het bouwplan:**
  - De WebSocket accepteert eerst en sluit dan met 4401: een weigering vóór `accept` komt als 1006 aan.
  - De 401-logica staat in `router/guard.ts` (`goToLogin`) en wordt via `setUnauthorizedHandler` geregistreerd,
    om een importcyclus `api → router → store → api` te voorkomen.
  - De rem weigert na de 10e fout ook het goede wachtwoord; `boundary` is `JSON(none_as_null=True)`.
- **Vastgelopen op:** het verschil tussen de foutcodetabel ("de `detail` gaat naar de gebruiker") en `useApiError`
  (toont nooit `detail`). Voorgelegd aan de leider.

## Leider

- **Mergen:** niet nodig (sequentieel op de sprintbranch).
- **Controles na de fase:** zelf opnieuw gedraaid op `26d11ef`: 107 backend, 121 frontend, lint/build/ruff groen.
- **Besluit:** `useApiError` blijft de backend-`detail` negeren; schermen geven `messages` per status mee met de
  teksten uit de foutcodetabel (vastgelegd in "Stand na fase 1").
- **Voorgelegd aan de gebruiker:** niets.
- **Todo's:** geen. **Open vragen:** geen.

## Werkwijze

- **Ging goed:** de agent leverde een volledig rapport met afwijkingen en tips voor de tracks (bijv. `selectinload`
  voor track A). De gegenereerde types tegen Postgres vingen een fout die de SQLite-tests misten (JSON-`null` in
  plaats van SQL `NULL`).
- **Ging minder:**
  - De foutcodetabel in het bouwplan zei dat de `detail` naar de gebruiker gaat, terwijl de bestaande
    `useApiError` dat bewust nooit doet. Het bouwplan was niet getoetst aan de bestaande frontend-conventie.
  - Twee tussencommits zijn niet op zichzelf groen.
  - Het gedrag van WebSocket-closecodes vóór `accept` moest de agent zelf uitzoeken.
- **Verbetervoorstellen:**
  1. In de skill `sprint-plan` (mode 1, de foutcodetabel): de tabel toetsen aan de bestaande foutweergave
     (`useApiError`) en expliciet zeggen of de tekst uit `detail` of uit `messages` komt.
  2. Een controle per commit (pre-commit of `git rebase --exec` door de leider) zodat elke commit groen is.
  3. Een korte notitie in `backend-rules.md`: een WebSocket sluit met een eigen code pas ná `accept`.
