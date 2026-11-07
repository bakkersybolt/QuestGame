---
onderwerp: Onboarding (communicator verbinden, controlescherm)
categorie: onderdeel
trefwoorden: [onboarding, koppelen, speler, code, player-login, rol, controlescherm, console, wachters, meters, opdracht, berichten, mode, reset, ontkoppelen, kaart, player-map, console stream, maatje, cancelled, testopdracht, energie, eerste contact, signal, reeks, vervolgopdracht, beoordeling, fully_charged, sync]
code:
  - backend/app/services/onboarding.py
  - backend/app/services/evaluation.py
  - backend/app/services/first_contact.py
  - backend/app/services/player.py
  - backend/app/services/console.py
  - backend/app/services/console_events.py
  - backend/app/services/player_map.py
  - backend/app/api/v1/endpoints/
  - frontend/src/views/player/
  - frontend/src/stores/console.ts
  - frontend/src/components/player/useFirstContact.ts
bijgewerkt: sprint-6
---

# Onboarding

Stroom C en D uit `.docs/ontwerp/02-gebruikers-en-stromen.md`.

## Hoe het werkt

1. De beheerder kiest op #9 een code van 4 cijfers (`devices.login_code`, uniek). De QR-code op de communicator wijst naar `/c/<device_id>` (#10).
2. `POST /auth/player-login` (`services/player.py`) controleert de code (rem: `player_login_throttle`) en geeft een spelercookie (zie [Inloggen](inloggen.md)).
3. De eerste keer koppelt `link_device` (`services/onboarding.py`) in één transactie, met een rij-lock op de speler:
   - `devices.player_id`, `players.onboarded_at`, `comm_energy` 5 en `buddy_element` uit het jaargetijde (Nederlandse datum);
   - vier `guardians` (`offline`), negen `meters` (`battery`, `movement`, `connection` werken, de rest `needs_repair`), de eerste opdracht uit `quest_catalog.py` en het bericht "Communicatie-energie laag!";
   - `devices.mode` = `low_energy` (onder 50 energie, anders `connected`).
4. Het endpoint publiceert `mode` en `compass` retained (`publish_mode`, `publish_compass`); de communicator verandert van kop en spreekt zelf (zie [Stem](stem.md)). Daarna `notify_console`.
5. #2 haalt `GET /console` op (`build_console_read`: rang, energie, wachters, meters met waarden, open opdracht, 20 nieuwste berichten, communicator). De WebSocket `/console/stream` stuurt alleen `{"type": "console"}`; de frontend haalt dan alles opnieuw op. Seintjes komen na koppelen, reset, `PUT /player`, een gelezen bericht, een beoordeling, en bij `status` of `telemetry` van de gekoppelde communicator.
6. #11 haalt `GET /player-map`: genummerde plekken met afstand en richting, zonder coördinaten of adres; `overzij_color` = energie. De speler krijgt `map.svg` met `aria-label="Kaart van je erf"`.

Er is één speler (`ensure_player` bij het opstarten). Een tweede login met een gekoppelde communicator geeft alleen een cookie.

| Actie | Effect |
| :--- | :--- |
| `POST /devices/<id>/unlink` | `player_id` leeg, `mode` `unlinked`; voortgang en code blijven |
| `POST /player/reset-onboarding` (alleen beheerder) | wachters, meters, berichten en opdrachten weg, energie 5, `onboarded_at` en maatje leeg, communicator(s) ontkoppeld en `unlinked`; code blijft |
| Nieuw apparaat | publiceert meteen `unlinked` |
| `POST /player/test-quest` (alleen beheerder) | de open opdracht (bijv. de onboardingopdracht) wordt `cancelled`; na een reset en opnieuw koppelen is hij er weer. Zie [Kompas](kompas.md) |

## Energie, eerste contact en reeks

Na elk rondje roept `close_outing` `evaluate_outing` aan (zie [Rondjes](rondjes.md)).

| Stap | Regel (`services/evaluation.py`, `services/first_contact.py`) |
| :--- | :--- |
| Beoordelen | Per type: `run_intervals` renstukken ≥ `seconds` − 2; `stand_still` langste stilstuk; `be_outside` buitenseconden; `go_to_place` kleinste afstand ≤ `radius_m` |
| Energie | `beloning × fractie`, half naar boven afgerond, tot 100; deels gehaald houdt minstens 1 over voor het vervolg |
| Deels | quest `partial` + vervolgopdracht (`follow_up`, `parent_quest_id`, rest van de beloning); `be_outside` vraagt minstens 5 minuten |
| Niets gehaald | quest blijft `open`, geen energie |
| Eerste contact (< 35 → ≥ 35, één keer) | maatje `revealed_at` (blijft `offline`), video-bericht + half bericht (clarity 45), `signal` `contact` naar online communicators (offline of broker weg: alleen een waarschuwing) |
| Reeks | na `completed` van de eerste opdracht of een stap (ook via vervolg) en energie ≥ 35: volgende stap uit `ONBOARDING_SERIES` |
| 100% | bericht `onboarding_fully_charged`, geen nieuwe opdracht; `GET /console` geeft `fully_charged` |
| Daarna | `mode` (vanaf 50 `connected`), `compass`, `notify_console` |
| Opnieuw berekenen | alleen meting, details, fractie en `passed`; nooit energie, quests of berichten |

`GET /console` geeft ook `sync` (alleen een rondje met `receiving`, niet elk stuk) en `series`.

## Waar in de code

| Wat | Pad |
| :--- | :--- |
| Modellen (migratie `0006_onboarding`) | `backend/app/models/{player,guardian,meter,message,quest}.py` |
| Wachternamen en rang | `backend/app/services/console.py` (`GUARDIAN_NAMES`, `RANK`) |
| Spelerschermen | `frontend/src/views/player/`, `frontend/src/components/player/` |
| Store en stream | `frontend/src/stores/console.ts`, `frontend/src/composables/useConsoleStream.ts` |
| Weergaveregels (blokjes, ▒) | `frontend/src/components/player/consoleDisplay.ts` |
| Reeks, vervolgteksten en vaste berichten | `backend/app/services/quest_catalog.py` (`ONBOARDING_SERIES`, `FIRST_CONTACT_*`, `FULLY_CHARGED_*`) |
| Standen van #2 (`data-state`, op volgorde): `first_contact`, `receiving`, `fully_charged`, `no_quest`, `partial`, `first_quest`/`waiting`/`charging`/`on_the_way` | `frontend/src/views/player/ConsoleView.vue` |
| Eerste contact op #2 (flitsen, ruis ~3 s, `prefers-reduced-motion`) | `frontend/src/components/player/useFirstContact.ts`, `ConsoleVideo.vue` |

## Beheer en valkuilen

- Foutteksten staan in de foutcodetabel van `.docs/sprints/sprint-5-onboarding/bouwplan.md`; de frontend toont nooit de backend-`detail`.
- De melding "Ik ga rennen!" onthoudt per opdracht in `localStorage` (`questgame-quest-alert-<id>`) dat hij dicht is.
- `GET /console` zonder koppeling geeft 409; de beheerder ziet "Nog geen communicator gekoppeld".
- Zonder hardware testen: start `tools/simulate_device.py`, kies op #9 een code, open de spelerlink en tik de code; de simulator logt `mode=low_energy` en "🔊 Verbonden. Energie laag.". De e2e-test `frontend/e2e/onboarding.spec.ts` doet hetzelfde.
- Taken (code kiezen, ontkoppelen, reset): [Beheer](../beheer.md).

## Zie ook

- [Inloggen en sessies](inloggen.md)
- [Stem van de communicator](stem.md)
- [Koppeling met de hardware](koppeling.md)
