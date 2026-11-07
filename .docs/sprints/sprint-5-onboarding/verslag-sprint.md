# Sprint 5 – Onboarding (sprintverslag)

Plan: [`bouwplan.md`](bouwplan.md). Faseverslagen: [fase 1](verslag-fase-1-fundament.md),
[fase 2](verslag-fase-2-tracks.md), [fase 3](verslag-fase-3-integratie.md).

## Samenvatting

Een kind kan nu zijn communicator koppelen: QR-link openen, code van 4 cijfers tikken, en het komt op het
controlescherm met vier offline wachters, de meters, 5 % energie en de eerste opdracht. De kop van de communicator
gaat van rood knipperen naar grijs met goud en de robotstem zegt "Verbonden. Energie laag." De beheerder kiest de
code, ziet de koppeling en kan de onboarding opnieuw starten.

## Opgeleverd

- [x] **23. Communicator verbinden:** spelerinlog met rem per communicator, rollen beheerder/speler in het cookie,
  koppelen in één transactie, blok Koppeling op #9, #8 Instellingen met "Onboarding opnieuw starten",
  `provision_device.py --code`, retained topic `mode`, de kop volgt `mode`.
- [x] **24. Controlescherm:** #2 met wachters, meters, energie, opdracht en berichten; live via `/console/stream`.
- [x] **25. Computerstem:** `make_phrases.py` (macOS `say` + robot-effect), WAV's in LittleFS, afspelen via I2S,
  stem bij een wisseling van `mode`, `play_phrase` voor beheer en tests; de simulator logt "🔊 <tekst>".
- [x] **26. Kaart voor de speler:** #11 met plekken (afstand en richting), "Jouw basis" en het grauwe Overzij-beeld.

## Uitproberen

1. `appcreator dev`; bord aan → rood knipperen, "Niet verbonden. Log in."
2. Beheer → Apparaten → firebeetle → blok Koppeling: kies een code (bijv. 3751).
3. Open de spelerlink `/c/firebeetle` op de tablet en tik de code → controlescherm, kop grijs met goud, stem.
4. "Ik ga rennen!" → "Neem je communicator mee naar buiten"; Kaart → je plekken.
5. Beheer → Instellingen → "Onboarding opnieuw starten" → kop weer rood, stem, tablet "Nog geen communicator gekoppeld".
6. Zonder hardware: `backend/.venv/bin/python tools/simulate_device.py` in plaats van het bord.

## Controles

| Controle | Resultaat |
| :--- | :--- |
| Backend `pytest` | 743 geslaagd, 4 overgeslagen |
| Backend `ruff check .` | schoon |
| Frontend `npm run lint` / `npm run build` | OK / OK |
| Frontend `npm run test` | 3× 555 geslaagd, niets flaky |
| End-to-end | 19/19 (`onboarding.spec.ts`: stroom D stap 1–5 plus opnieuw starten, met simulator en broker) |
| Firmware `pio run -e dev/prod/ota`, `pio test -e native` | OK, 46/46; flash 17,7 %, heap na verbinden 228 KB |
| Op het bord (stop 1 en 2) | stop 1 door agent via OTA; stop 2 door de gebruiker vrijgegeven ("je mag de sprint afsluiten") |

## Documentatie

| Document | Wijziging | Waarom |
| :--- | :--- | :--- |
| `docs/onderdelen/onboarding.md` | uitgeschreven | stroom D, koppelen, console, kaart, reset |
| `docs/onderdelen/stem.md` | gevuld | `make_phrases.py`, WAV's, afspelen |
| `docs/onderdelen/inloggen.md` | gewijzigd | rollen, nieuw cookie, rem per communicator |
| `docs/onderdelen/koppeling.md`, `firmware.md` | gewijzigd | topic `mode`, `play_phrase`, kop |
| `docs/onderdelen/uitstraling-en-navigatie.md` | gewijzigd | menu, spelerschermen, elementtokens |
| `docs/architectuur.md`, `testen.md`, `beheer.md`, `lokaal-ontwikkelen.md`, `onderdelen/hulp.md`, `README.md` | gewijzigd | rollen, e2e-project `flows`, `E2E_FRONTEND_ONLY`, beheertaken |
| `frontend/src/content/help/speler/*` | toegevoegd | verbinden, controlescherm, kaart |
| `frontend/src/content/help/beheer/instellingen.md`, `apparaten/koppeling.md` | toegevoegd | #8 en blok Koppeling |
| `frontend/src/content/help/aan-de-slag/welkom.md`, `inloggen.md` | gewijzigd | geen "avontuur" meer, inloggen met code |

## Afwijkingen van het ontwerp

- De backend stuurt geen `play_phrase` bij het koppelen; de communicator spreekt zelf bij een wisseling van `mode`
  (`05-api-en-toegang.md`, `overzicht.md`).
- Onbekende zin → `invalid_args`, geldige zin zonder WAV → `not_found` (`05-…`, `03-hardware…`).
- `player-login`, `reset-onboarding` en `messages/{id}/read` geven 204; sluitcode 4403 voor een speler op `/devices/stream`.
- `POST /player/reset-onboarding` alleen voor de beheerder (na de documentatieronde hersteld, `8dda949`).
- `players.buddy_element` nullable tot de eerste koppeling; reset maakt hem weer leeg.
- De speler krijgt `map.svg` zonder adres.

## Open vragen en todo's

- Open vragen: nieuw `.docs/open-vragen/palet-spelerschermen.md` (aanbevolen: hele app naar "Runen van Overzij").
  Blijven open: `meters-op-controlescherm.md` (optie 1 aangenomen), `knop-op-controller.md`.
- Todo's: opgelost `.todos/backend/tests/migratietests-zonder-omgevingsvariabele.md`,
  `retained-mode-wissen-bij-verwijderen` (fase 1 aangemaakt, fase 3 opgelost). Open: `.todos/frontend/e2e/eigen-broker-voor-e2e.md`.

## Commits op main

- 46 commits op `sprint/5-onboarding`, met de merges van de tracks: `ad59552` (A), `7ca5c1b` (B), D, C, `c0c452c` (E).

## Cijfers

| | |
| :--- | :--- |
| Fases | 3 (2 sequentieel, 1 parallel) |
| Agents gestart | 8 (fundament, 5 tracks, integratie, documentatie) |
| Parallelle tracks | 5 |
| Mergeconflicten | 0 |
| Herstelrondes na falende controles | 0 |
| Handmatige ingrepen (leider / gebruiker) | 2 / 0: aanvulling `notify_console` na unlink naar track A; reset alleen voor beheerder |

## Evaluatie werkwijze

**Ging goed**

- Contract eerst werkte: fixtures uit het fundament kwamen exact overeen met de echte backend; vijf tracks zonder conflicten
  of eigendomsschendingen; C en D bouwden zonder backend.
- Een gat dat track B bij track A zag, werd via de leider nog tijdens het werk opgelost.
- Agents testten zelf op het bord via OTA (stop 1, stem en kop); de e2e vond een echte fout.

**Ging minder**

- Elke hardware-agent schreef opnieuw een MQTT-meekijkscript (fundament, E, integratie).
- De shell-guard weigert heredocs en `sed -i -e`; elke track zocht omwegen.
- `npm run lint` vangt de type-fouten van `vue-tsc --build` niet; track C zag ze pas bij build.
- De Playwright-config start altijd de backend; e2e-specs delen een speelveld, waardoor de onboarding-spec in een
  apart project na de andere moest.
- De rechten van `reset-onboarding` klopten niet met het ontwerp; geen test vergeleek de rol per endpoint met `05-…`.
- De integratie-agent wijzigde een rules-bestand zonder dat de prompt zei dat dat akkoord vraagt.
- `FIRMWARE_VERSION` had geen eigenaar toen alleen een track de firmware wijzigde.

**Verbetervoorstellen**

1. **`tools/watch_device.py`:** een klein MQTT-meekijkscript (log/mode/cmd, beheercredentials uit `.env`, nooit tonen),
   genoemd in de skill `esp32-development`. *Waarom:* drie agents schreven het opnieuw. *Effect:* snellere controle op het bord.
2. **`npm run lint` met `vue-tsc --build`** (of een `npm run check`). *Waarom:* type-fouten pas bij build. *Effect:* eerder rood.
3. **Rol per endpoint in het fundament vastleggen en testen:** in de skill `sprint-plan` een kolom "Wie mag" in de
   endpointlijst, en `test_roles.py` die elke route tegen die lijst controleert. *Waarom:* reset stond verkeerd.
   *Effect:* rechtenfouten vangen in het fundament.
4. **Subagent-prompt (skill `sprint-plan`):** "Wijzig `.claude/`, `CLAUDE.md` en skills niet; stel het voor in je rapport",
   de testnaamconventie van het project, en `FIRMWARE_VERSION` als eigendom van de track die de firmware wijzigt.
   *Waarom:* rules-wijziging zonder akkoord, verkeerde testnamen, geen versie-eigenaar. *Effect:* minder nawerk in de integratie.
5. **E2E-specs onafhankelijk maken:** een reset-endpoint alleen bij DEBUG (of per spec een eigen speelveld), en in het
   bouwplan van een e2e-fase noemen welke gedeelde staat bestaande specs aannemen. *Waarom:* project `flows` was een omweg.
   *Effect:* specs in elke volgorde.
6. **`TEST_DATABASE_URL` in de hoofd-`backend/.env`** (bijv. `questgame_test`). *Waarom:* de pre-commit-hook slaat daar de
   Postgres-migratietests over. *Effect:* migraties bij elke commit echt getest.

**Status na de keuze van de gebruiker**

1. Doorgevoerd (`69e9c04`): `tools/watch_device.py` (watch/mode/cmd, `--until`, `--seconds`), sectie in de skill `esp32-development`.
2. Doorgevoerd (`005888b`): `npm run lint` draait `vue-tsc --build`.
3. Doorgevoerd (`005888b`): skill `sprint-plan`, "Who may, per endpoint" in het fundament.
4. Doorgevoerd (`005888b`): skill `sprint-plan`, prompt verbiedt wijzigingen in `.claude/`/`CLAUDE.md`, noemt de
   testnaamconventie; `FIRMWARE_VERSION` is van de track die de firmware wijzigt.
5. Todo: `.todos/frontend/e2e/specs-onafhankelijk-maken.md`.
6. Doorgevoerd (lokaal, niet in git): `TEST_DATABASE_URL` naar `questgame_test` in `backend/.env`; migratietests 6/6 groen.

De regel over de elementtokens in `.claude/rules/design-rules.md` (fase 3) is door de gebruiker goedgekeurd.
