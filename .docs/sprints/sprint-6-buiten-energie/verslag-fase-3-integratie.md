# Sprint 6 – fase 3: Integratie (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 3".

- **Modus:** sequentieel
- **Periode:** 2026-11-07, ~33 minuten
- **Resultaat:** klaar; de hardwarestop door de gebruiker volgt

## Agents

### Fase-agent

- **Branch:** `sprint/6-buiten-energie`
- **Gebouwd:** de zes open punten uit fase 2 (één telling voor #2 en #7, Open-Meteo offline in tests, simulator in
  `docs/beheer.md`, `FakeWebSocket` met `OutingEvent`, kompas-getters in de firmware, todo), types opnieuw
  gegenereerd, snapshotscenario `outings.json` met een setupstap in `api_snapshot.py`, e2e `outings.spec.ts`,
  screenshots, ontwerp 01–06, drie open vragen gesloten, OTA naar het dev-bord.
- **Tests toegevoegd:** `outings.spec.ts` (stap 1–5 + foutgevallen), 3 tests voor `api_snapshot.py`,
  `test_sync_counts_the_same_chunks_as_the_outing_page`.
- **Controles:** pytest 1275, ruff, frontend 654, e2e 35/35, firmware dev/prod/ota en native 115 – alles groen op
  `39c86ac`.
- **Commits:** `23d4228`, `57ceed5`, `4cde8a6`, `cb72e31`, `f413a90`, `83a86b0`, `bba80c0`, `da12622`, `c11de1c`,
  `da298b4`, `ddba9a3`, `aea87dd`, `499025b`, `2a6f39f`, `39c86ac`.
- **Gevonden bugs:**
  1. #2 bleef op "Log komt binnen…" hangen, omdat elk stuk van de laatste 3 minuten telde (op hardware altijd).
     `receiving` alleen nog bij een `receiving`-rondje.
  2. De simulator verschoof scenario's met losse seconden; de backend knipt per klokminuut, dus 1 op 6 runs bleef
     een rondje open en faalde de e2e. Verschuiving nu in hele minuten.
  3. Twee lay-outfouten op 390 px (questknop, horizontale scroll op #6).
- **Snapshotvergelijking:** 8 antwoorden, vorm gelijk aan de fixtures; bug 1 gevonden in de waarden.
- **Dev-bord:** OTA gelukt, 0.7.0 online, elke minuut een logstuk met ack, `signal` ack, heap ~223 KB.
- **Afwijkingen van het bouwplan:** `onboarding.spec.ts` in een eigen project `flows-last` om de volgorde vast te
  zetten; `docs/beheer.md`-tekst als tabelrij (woordlimiet).
- **Vastgelopen op:** niets blokkerends.

## Leider

- **Mergen:** niet nodig.
- **Tijdens de fase:** de gebruiker zette het dev-bord aan; de leider gaf de agent opdracht tot OTA en een controle
  op het bord.
- **Voorgelegd aan de gebruiker:** de hardwarestop.
- **Todo's:** nieuw `vervallen-rondje-melden`, `scenariostappen-na-elkaar-in-de-tijd`.
- **Open vragen:** gesloten `rondje-log-op-sd-of-flash`, `buiten-score-zonder-uv`, `energie-na-eerste-contact`.

## Werkwijze

- **Ging goed:** de snapshotvergelijking en de echte hardware vingen samen een bug (`sync.receiving`) die alle unit
  tests van track B miste. De OTA-test liet zien dat het continue log op het bord werkt voordat de gebruiker naar
  buiten gaat.
- **Ging minder:**
  - Een e2e-fout die 1 op 6 keer optrad kostte de meeste tijd; de oorzaak was een aanname in de simulator
    (verschuiving in seconden) die geen backendtest controleerde.
  - De eerste snapshotrun riep echt Open-Meteo aan (testbackend zonder `EXTERNAL_FIXTURES_DIR`).
  - `appcreator` is een shell-alias; agents moeten het volledige pad gebruiken.
  - Een track-B-regel ("stuk in de laatste 3 minuten") was in de unit tests logisch, maar fout voor echte hardware die
    altijd stuurt.
- **Verbetervoorstellen** → meenemen in het sprintverslag:
  1. Een backendtest die elk simulatorscenario op een willekeurige "nu" afspeelt en controleert dat het rondje
     `evaluated` wordt, vóór de e2e.
  2. In de skill `esp32-development`: `appcreator` via het volledige pad aanroepen vanuit een agent.
  3. Testbackends voor snapshots altijd met `EXTERNAL_FIXTURES_DIR` starten (in `api_snapshot.py` of de werkafspraken).
