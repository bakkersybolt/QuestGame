# Sprint 5 – fase 2: Tracks (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 2".

- **Modus:** parallel (5 tracks)
- **Periode:** 2026-11-07, ± 15 minuten (langste track)
- **Resultaat:** klaar

## Agents

### Track A – Koppeling en beheer (backend)

- **Branch:** `sprint-5/fase-2-a` — commits `ad4521f`, `bfff5ae`
- **Gebouwd:** player-login met rem per communicator, koppelen, reset, ontkoppelen, login-code, `provision_device.py --code`, `docs/beheer.md`.
- **Tests:** drie contracttests echt, `test_onboarding.py` (23), `test_player.py` (5), `test_provision_device.py` (9). pytest 711 groen.
- **Afwijkingen:** `mode_for_energy` (mode uit energie), reset zet ook `buddy_element` leeg, tweede inlog publiceert niets.
- **Vastgelopen op:** niets. Aanvulling van de leider tijdens het werk (`notify_console` na unlink) verwerkt.

### Track B – Controlescherm en kaart (backend)

- **Branch:** `sprint-5/fase-2-b` — commits `45caed2`, `4c20611`
- **Gebouwd:** console, berichten lezen, WS met seintjes (ook bij status/telemetrie, zonder `app/iot/` te wijzigen), spelerkaart.
- **Tests:** `test_console.py` (22), `test_player_map.py` (7), twee contracttests. pytest 688 groen.
- **Afwijkingen:** eerste seintje direct na openen van de WS; seintje na het lezen van een bericht.
- **Vastgelopen op:** niets. Signaleerde dat unlink geen seintje gaf → doorgezet naar track A.

### Track C – Spelerschermen (frontend)

- **Branch:** `sprint-5/fase-2-c` — commits `9d0da0a`, `2db4ea2`, `a4b566a`
- **Gebouwd:** #10, #2, #11, `/start`, SVG-componenten, store en stream, help `speler/*`.
- **Tests:** 63 unit-tests, `player-screens.spec.ts` 8/8 (met eigen config). `npm run test` 523 groen.
- **Afwijkingen:** verbindingspil volgt de mockup (< 35 % "Geen netwerk"); "Voorlezen" en duimknoptekst weggelaten;
  kaart als `<img>`; fixtures gekopieerd in de e2e-spec; donker thema niet afgedwongen.
- **Vastgelopen op:** ontbrekende elementtokens; Playwright-config start altijd de backend.

### Track D – Beheerschermen (frontend)

- **Branch:** `sprint-5/fase-2-d` — commits `64cb379`, `29cea14`, `bb590b0`, `edf8d95`
- **Gebouwd:** #8 Instellingen, blok Koppeling op #9, store `player.ts`, twee helpartikelen.
- **Tests:** 32 nieuwe tests. `npm run test` 493 groen.
- **Afwijkingen:** "Wit: verbonden", "Code wissen"; API-aanroepen in het component (services buiten eigendom).
- **Vastgelopen op:** niets.

### Track E – Kop en stem (firmware en tools)

- **Branch:** `sprint-5/fase-2-e` — commits `7c7e121`, `3b21dd6`, `15bdb55`, `2033786`
- **Gebouwd:** head, voice, `lib/wav`, `make_phrases.py` met twee WAV's, simulator met stem.
- **Tests:** `test_head` (7), `test_wav` (6), `test_make_phrases.py`, simulatortests. native 46 groen, pytest 664 groen.
- **OTA op het dev-bord:** firmware en LittleFS; opstartstem, stem bij wisseling, geen stem bij dezelfde waarde,
  `play_phrase` met dedup, herstart zonder stem in `low_energy`, heap 228 KB. Bord terug op `unlinked`.
- **Afwijkingen:** gouden randje = om de andere led; `invalid_args` voor onbekende zin; `FIRMWARE_VERSION` niet verhoogd.

## Leider

- **Mergen:** A en B direct na binnenkomst (pytest 738), dan D (frontend 493), C (frontend 555), E (firmware OK, pytest 745).
  Geen conflicten. Eigendomscheck bij alle vijf: 0 bestanden buiten eigendom.
- **Controles na mergen:** alles groen.
- **Voorgelegd aan de gebruiker:** niets.
- **Todo's / open vragen:** geen nieuwe; de paletvraag gaat naar de integratie/open vragen.

## Werkwijze

- **Ging goed:** vijf tracks zonder eigendomsschendingen of conflicten; door de fixtures en stubs uit het fundament konden
  C en D zonder backend bouwen. Een track (B) die een gat zag bij een andere track (A) kon via de leider nog tijdens het werk worden opgelost.
- **Ging minder:** de shell-guard weigert heredocs en `sed -i -e`, wat elke track omwegen kostte. De Playwright-config kan
  niet zonder backend. `npm run lint` vangt type-fouten in `vue-tsc --build` niet (track C zag ze pas bij build).
  Testbestandsnamen in de prompt (`*.test.ts`) klopten niet met het project (`__tests__/*.spec.ts`).
  De stap "testdatabase aanmaken" is voor tracks zonder modelwijzigingen overbodig.
  Niemand verhoogt `FIRMWARE_VERSION` als alleen een track de firmware wijzigt.
- **Verbetervoorstel:**
  1. Een klein MQTT-meekijkscript (`tools/watch_device.py`: log/mode/cmd) — scheelde track E veel tijd.
  2. Playwright: een project/vlag voor specs zonder backend (`E2E_FRONTEND_ONLY`).
  3. `npm run lint` ook `vue-tsc --build` laten draaien (of een `npm run check`).
  4. Skill `sprint-plan`: `FIRMWARE_VERSION` toewijzen aan de track die de firmware wijzigt (of `platformio.ini`-versie
     buiten de gedeelde lijst halen), en de testnaamconventie van het project in de prompt.
