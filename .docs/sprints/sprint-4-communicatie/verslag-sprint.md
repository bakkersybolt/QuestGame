# Sprint 4 – Communicatie (sprintverslag)

Plan: [`bouwplan.md`](bouwplan.md). Faseverslagen: [fase 1 – fundament](verslag-fase-1-fundament.md),
[fase 2 – tracks](verslag-fase-2-tracks.md), [fase 3 – integratie](verslag-fase-3-integratie.md).

## Samenvatting

De echte controller praat nu met de app. De firmware draait op de DFRobot FireBeetle 2 ESP32-S3 en verbindt met de
thuis-wifi en de broker. De beheerder ziet hem live (een paar keer per seconde) en meet de vertraging met een ping.
Nieuwe firmware gaat zonder kabel vanaf de laptop naar de controller. Start die niet goed op, dan valt de controller
vanzelf terug op de vorige versie. Alles is door de gebruiker op de echte hardware getest.

## Opgeleverd

- [x] **10. Controller op de FireBeetle:**
  - 16 MB flash met 2× 6 MB app + ~3,9 MB LittleFS, en 8 MB PSRAM;
  - instellen via USB;
  - online in de app, met IP en opstartreden;
  - `blink`.
- [x] **11. Live data:**
  - het commando `live` (1–10 Hz, hooguit 300 s, stopt vanzelf) op het topic `live`, dat niet wordt opgeslagen;
  - `ping` met `latency_ms`;
  - tab **Live** op #9 Apparaten met grafieken voor heap, PSRAM, RSSI en temperatuur;
  - tijd via NTP.
- [x] **12. OTA met PlatformIO:**
  - `appcreator flash --env ota`, met `OTA_PASSWORD` en `OTA_HOST` uit de `.env` in de projectroot;
  - `boot_guard`: een nieuwe firmware is pas goed na een MQTT-verbinding; anders volgt na 120 s wifi een rollback;
  - de melding "Teruggezet na mislukte update" in de app.

## Uitproberen

1. Start `appcreator dev` (niet `./dev.sh`: dan zie je de controllerlogs niet) en open http://localhost:5300.
2. Ga naar **Apparaten → firebeetle**. Op **Overzicht** zie je firmware 0.2.0, het IP-adres en de opstartreden.
3. Ga naar de tab **Live**, kies 60 s en 5 Hz, en druk op **Start**. De grafieken lopen en stoppen vanzelf. **Ping**
   toont de vertraging in ms.
4. Een update: verhoog `FIRMWARE_VERSION` in `firmware/platformio.ini` en draai `appcreator flash --env ota`.
   Daarna toont de app de nieuwe versie.
5. Zonder hardware: `backend/.venv/bin/python tools/simulate_device.py`. Met `--rollback` zie je de melding over de
   mislukte update.

## Controles

| Controle | Resultaat |
| :--- | :--- |
| Backend `pytest` | 464 geslaagd, 3 overgeslagen (de migratietests, apart met `TEST_DATABASE_URL` 4/4 groen) |
| Backend `ruff check .` (+ `tools`) | schoon |
| Frontend `npm run lint` | geslaagd |
| Frontend `npm run build` | geslaagd |
| Frontend `npm run test` | 3× 364 geslaagd |
| Firmware `pio run -e dev/prod/ota`, `pio test -e native` | geslaagd; dev 14,7 % flash, RAM 15,6 %; native 13/13 |
| End-to-end stromen | `devices-live.spec.ts` (live, stop, ping, rollback, fouten) met de echte simulator en broker, 3× groen; volle e2e-suite 3× 10/10 |
| Hardware (gebruiker, FireBeetle) | instellen, online, live 5 Hz, ping 27–133 ms, OTA naar 0.2.0, rollback van 0.3.0, opnieuw verbinden na broker uit en aan |

## Documentatie

| Document | Wijziging | Waarom |
| :--- | :--- | :--- |
| `docs/onderdelen/firmware.md` | gewijzigd | nieuwe modules, de flash-indeling, OTA en rollback, `busy`, de opstartredenen |
| `docs/onderdelen/koppeling.md` | gewijzigd | topic `live`, `ping`, wat er wordt opgeslagen, de ACL-aanvulling, gevolg van "Nieuw wachtwoord" |
| `docs/beheer.md` | gewijzigd | "Firmware bijwerken via OTA" en problemen uit de hardwaretest (Lokaal netwerk, Bluetooth-poort, `dev.sh`) |
| `docs/configuratie.md` | gewijzigd | `OTA_PASSWORD`, `OTA_HOST`, `FIRMWARE_VERSION`, `BOOT_GUARD_SELFTEST_FAIL` |
| `docs/testen.md` | gewijzigd | de e2e heeft de broker en de simulator nodig |
| `docs/lokaal-ontwikkelen.md` | gewijzigd | `dev.sh` leest geen USB mee; macOS-toestemming voor OTA |
| `docs/architectuur.md` | gewijzigd | het bord, OTA, en de code van de apparatenschermen en de firmware |
| `tools/README.md`, `firmware/README.md` | gewijzigd | opties van de simulator, het OTA-wachtwoord, de OTA-upload |
| `frontend/src/content/help/apparaten/live-en-bijwerken.md` | toegevoegd | live meekijken, ping, rollback |
| `frontend/src/content/help/apparaten/apparaat.md` | gewijzigd | tabs, IP, opstartreden, "Nieuw wachtwoord" |

## Afwijkingen van het ontwerp

- OTA hoorde volgens het ontwerp niet bij de PoC. Nu hoort OTA via PlatformIO er wel bij; OTA via de backend staat
  als open vraag. Bijgewerkt in `03-hardware-en-koppeling.md` en `08-randvoorwaarden-en-scope.md`.
- `devices.ip` en `devices.reset_reason` zijn nieuw (`04-datamodel.md`). #9 Apparaten heeft tabs (`06-schermen.md`).
- `OTA_HOST` is verplicht; er is geen standaardhost. De rollback telt alleen bij onafgebroken wifi.
- Foutcodetabel: bij 404 en 503 toont de frontend eigen teksten in plaats van de backend-`detail` (herzien in fase 3).

## Open vragen en todo's

- Open vragen: nieuw `.docs/open-vragen/ota-via-backend.md` en `.docs/open-vragen/rondje-log-op-sd-of-flash.md`
  (sprint 6).
- Todo's:
  - nieuw `.todos/.claude/skills/skills-flash-indeling-firebeetle-bijwerken.md` en
    `.todos/frontend/e2e/eigen-broker-voor-e2e.md`;
  - opgelost `.todos/firmware/hardware-onderdelen-kiezen.md`.

## Commits op main

- Merge van `sprint/4-communicatie` naar `main`. Belangrijkste commits:
  - `3b36478` (bord), `b5f6fc2` (contract), `7d256de` (migratie);
  - `1d15065` (MQTT-fix);
  - de merges `45ddca3` (B), `d3c72f3` (C) en `5e3ca47` (A);
  - `96aa292` (e2e), `b964336` en `fb9510b` (fixes uit de hardwaretest);
  - `99089fb` (versie 0.2.0);
  - `862ae85` (verbeteringen werkwijze), `1262611` (bevestiging bij "Nieuw wachtwoord").

## Cijfers

| | |
| :--- | :--- |
| Fases | 3 (2 sequentieel, 1 parallel) |
| Agents gestart | 6 (fundament, 3 tracks, integratie, documentatie) |
| Parallelle tracks | 3 |
| Mergeconflicten | 0 |
| Herstelrondes na falende controles | 1 (de migratietest verwachtte nog `0003`) |
| Handmatige ingrepen (leider / gebruiker) | 4 / 3. Leider: de fixes voor het MQTT-certificaat, de migratietest, de USB-buffer en het wachtwoord in de espota-uitvoer. Gebruiker: datakabel en BOOT+RST, toestemming voor "Lokaal netwerk", een nieuw OTA-wachtwoord. |

## Evaluatie werkwijze

**Ging goed**

- De rooktest op de hardware direct na het fundament (stop 1) vond een bug in de gegenereerde MQTT-code voordat er
  iets bovenop gebouwd was. De simulator had die nooit gevonden.
- Het fundament legde het contract, de event-types, de mocks en de UI-componenten vast. Daardoor bouwden drie tracks
  tegelijk zonder één conflict, met 0 bestanden buiten hun eigendom.
- De e2e draait met de echte simulator en broker, en ruimt zichzelf op.
- Elke hardwarefout werd met bewijs gevonden (broncode van esp-mqtt, broker-logs, database) en binnen enkele minuten
  gerepareerd.

**Ging minder**

- Drie fouten waren alleen op het echte bord te zien:
  - het CA-certificaat bij `mqtt://`;
  - de USB-buffer van 256 B;
  - de macOS-toestemming "Lokaal netwerk".
- De migratietests werden stil overgeslagen zonder `TEST_DATABASE_URL`, en zo kwam een fout uit fase 1 pas in fase 2
  boven.
- espota printte het OTA-wachtwoord; de gebruiker moest een nieuw wachtwoord kiezen.
- Het bouwplan ging ervan uit dat `${sysenv}` volstaat. Dat `appcreator flash` geen `.env` leest, bleek pas bij een
  vraag van de gebruiker.
- "Nieuw wachtwoord" in de app werkt zonder bevestiging en haalde de controller van de broker.
- De e2e naast de pre-commit-hook gaf één flaky time-out.

**Verbetervoorstellen**

1. **Migratietests overal laten draaien:** `test_migrations.py` leest `TEST_DATABASE_URL` ook uit `backend/.env`, of
   de pre-commit-hook exporteert hem. *Waarom:* de test werd in fase 1 stil overgeslagen. *Effect:* een fout in een
   migratie valt in dezelfde fase op. — **Status:** todo (`.todos/backend/tests/migratietests-zonder-omgevingsvariabele.md`)
2. **Een buffertest voor het instelbericht:** een native test die het langst mogelijke instelbericht naast de grootte
   van de USB-ontvangstbuffer en de regelbuffer van `serial_console` legt. *Waarom:* het instelbericht met het
   OTA-wachtwoord paste niet in 256 B. *Effect:* dit soort fouten valt op de laptop op in plaats van op de hardware.
   — **Status:** todo (`.todos/firmware/test/buffertest-instelbericht.md`)
3. **Een bereikbaarheidscheck in `ota_env.py`:** vóór de upload controleren of poort 3232 bereikbaar is, en anders
   een Nederlandse melding over "Lokaal netwerk" en `OTA_HOST`. *Waarom:* "Host Not Found" wees niet naar de echte
   oorzaak. *Effect:* direct de juiste oplossing. — **Status:** todo (`.todos/firmware/scripts/ota-bereikbaarheid-controleren.md`)
4. **Bevestiging bij "Nieuw wachtwoord":** een dialoog met "het apparaat moet daarna opnieuw via USB worden
   ingesteld". *Waarom:* de controller ging per ongeluk offline. *Effect:* geen onbedoelde storing. — **Status:**
   doorgevoerd (`f1af7de`, merge `1262611`)
5. **Skills bijwerken naar de FireBeetle:** `esp32-development` en `device-koppeling` noemen nog `min_spiffs.csv`
   en 1,9 MB, en kennen de valkuilen van de S3 nog niet (USB-buffer, `--port`, Lokaal netwerk). *Waarom:* volgende
   agents gaan anders uit van het oude bord. *Effect:* juiste aannames in sprint 5–7. — **Status:** doorgevoerd (`862ae85`)
6. **Hardware-sprints in de skill `sprint-plan`:**
   - een standaard rooktest na het fundament ("stop 1");
   - bij het voorbereiden de commando's die de gebruiker typt (`appcreator flash …`) naast de tooling leggen: leest
     het `.env`, welke flags heeft het?

   *Waarom:* stop 1 vond de MQTT-bug, en de `.env`-kwestie bleek pas laat. *Effect:* minder verrassingen in een
   hardware-sprint. — **Status:** doorgevoerd (`862ae85`)
7. **Werkafspraak "geen zware taken naast elkaar":**
   - e2e niet tegelijk met de pre-commit-hook of firmware-builds;
   - `npx prettier --check src/content/help` in de stap "Controleer" van de skill `documentatie`.

   *Waarom:* een flaky e2e-time-out, een trage OTA-build, en prettier die de frontmatter brak. *Effect:*
   betrouwbaardere controles. — **Status:** doorgevoerd (`862ae85`)
8. **Agents mogen via OTA naar het dev-bord uploaden** (regel in `koppeling-rules.md`, de skill `esp32-development`
   en `CLAUDE.md`): na het compileren `appcreator flash --env ota` naar het dev-bord, en zelf de logs controleren. De
   rollback is het vangnet. *Waarom:* bij elke firmwarefix moest de gebruiker flashen en logs plakken. *Effect:*
   agents testen zelf of hun firmware opstart en verbindt; de gebruiker test alleen nog de eindsituatie. —
   **Status:** doorgevoerd (`862ae85`)
9. **Fixes terug naar de AppCreator-template:** het CA-certificaat alleen bij `mqtts://`/`wss://`, de USB-buffer
   van 1024 B, en `--debug` weg bij espota. Ook een poortcontrole in `appcreator flash`. *Waarom:* de bugs zitten in
   elk gegenereerd project. *Effect:* volgende projecten hebben ze niet. Dit valt buiten deze repo. — **Status:**
   todo (`.todos/appcreator-template-fixes-terugzetten.md`)
10. **Gedeelde grafiek-testhulpen in het fundament van sprint 7:** `test/unovisStub.ts`, `makeAckEvent` en
    chart-tokens. *Waarom:* de unovis-mock staat nu in twee specs. *Effect:* minder dubbel werk bij de kalibratie.
    — **Status:** todo (`.todos/frontend/src/test/grafiek-testhulpen-in-fundament.md`)
