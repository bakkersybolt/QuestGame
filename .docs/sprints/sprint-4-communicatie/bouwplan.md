# Sprint 4 – Communicatie: bouwplan

Overdrachtsdocument voor de fases van sprint 4. De sprint wordt uitgevoerd door een leider-agent die de fases aan
subagents geeft (skill `sprint-plan`, mode 4). Start met: *"/sprint-plan uitvoeren sprint 4"*.

Plakken uit [`overzicht.md`](../overzicht.md): 10 (Controller op de FireBeetle), 11 (Live data) en 12 (OTA met
PlatformIO). Verslagen per fase en van de sprint staan in deze map (`verslag-fase-<n>-<titel>.md`,
`verslag-sprint.md`).

## Doel van de sprint

Na deze sprint praat de echte controller met de app. De firmware draait op de testhardware, de DFRobot FireBeetle 2
ESP32-S3-U (N16R8, zie `.docs/hardware/design-docs/componenten.md`). Hij verbindt met de thuis-wifi en de broker.
De beheerder ziet hem een paar keer per seconde live in de app en meet de vertraging met een ping. Een nieuwe
firmware gaat zonder kabel vanaf de laptop naar de controller. Start die niet goed op, dan valt de controller vanzelf
terug op de vorige versie. Er komen nog geen sensoren bij (die komen in sprint 7).

**Klaar als**, getest door de gebruiker op de FireBeetle:

1. Na flashen via USB (`appcreator flash`) en instellen (`tools/provision_device.py`) staat de controller online op
   #9 Apparaten, met firmwareversie, bord, IP en opstartreden. `blink` laat de led knipperen.
2. Op de tab **Live** loopt na "Start" een grafiek met heap, RSSI en chiptemperatuur op ~5 Hz. Na de ingestelde duur
   stopt hij vanzelf. De ping geeft in het thuisnetwerk minder dan ~200 ms.
3. `pio run -e ota -t upload` vanaf de laptop zet een nieuwe versie (hoger `FIRMWARE_VERSION`) op de controller, en
   die versie staat daarna in de app.
4. Een testbuild met `-D BOOT_GUARD_SELFTEST_FAIL=1` gaat via OTA op de controller. Die valt binnen ~2 minuten terug
   op de vorige versie, en de app toont dat de vorige opstart een rollback was.
5. Na wifi of broker uit en weer aan verbindt de controller vanzelf opnieuw, zonder te herstarten.

## Huidige situatie

Gecontroleerd op `main` (`12004a4`).

- **Firmware** (`firmware/src/`, gegenereerd door AppCreator, nog nooit op hardware getest):
  - `wifi_link.cpp`: verbinden en opnieuw verbinden met backoff.
  - `mqtt_link.cpp`: esp-mqtt in een eigen taak, TLS met `include/certs.h`, last will, commando's via een wachtrij,
    `MAX_COMMAND_LEN` 512.
  - `commands.cpp`: `blink` plus de ack.
  - `config_store.cpp` / `lib/provisioning/`: `DeviceConfig` in NVS.
  - `serial_console.cpp`: instellen via USB.
  - `broker_discovery.cpp`: mDNS, alleen bij `MQTT_DISCOVERY=1` (`env:dev`); start zelf `MDNS.begin(deviceId)`.
  - `main.cpp`: telemetrie (`heap`, `rssi`) elke `TELEMETRY_INTERVAL_MS`.
  - Het geheel compileert: flash 47,7 %, RAM 14,9 % op `esp32dev`.
- **`platformio.ini`**:
  - `board = esp32dev`, `espressif32 @ 7.1.3` (Arduino-framework 2.0.17), `min_spiffs.csv`, `LED_PIN=2`.
  - De boarddefinitie `dfrobot_firebeetle2_esp32s3` bestaat in het platform, maar gaat uit van 4 MB flash zonder
    PSRAM, en `ARDUINO_USB_MODE=1` zonder `ARDUINO_USB_CDC_ON_BOOT`.
  - Rollback staat aan in het framework (`CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE=y` in de sdkconfig van de S3).
- **Contract** (`contract/messages.json`, versie 1):
  - topics `telemetry`, `status`, `info`, `log`, `ack`, `cmd`;
  - commando `blink`;
  - foutcodes `unknown_command`, `invalid_args`, `unsupported_version`.
- **Backend** (`backend/app/iot/`):
  - `contract.py`: Pydantic-modellen, `DEVICE_KINDS`, `COMMAND_ARGS`.
  - `handlers.py`: slaat telemetrie op en geeft elk bericht door aan `hub.py` → WebSocket `/api/v1/devices/stream`.
  - `dynsec.py`: een rol per apparaat met `publishClientSend` per kind in `DEVICE_KINDS`. Een nieuw kind geldt dus
    alleen voor nieuwe apparaten.
  - `broker.py`: abonneert per kind op `devices/+/<kind>`.
  - `endpoints/devices.py`: `POST /devices/{id}/commands` (202, 422 bij een onbekend commando of ongeldige args, 503
    als de broker weg is). `CommandRead` heeft `created_at` en `acked_at`, maar geen vertraging.
- **Tools**:
  - `tools/provision_device.py` stuurt `{"provision": {...}}` over USB.
  - `tools/devtools.py` `find_serial_port` herkent VID `0x303A` (de eigen USB van de S3).
  - `tools/simulate_device.py` kent `blink`.
- **Frontend**:
  - `frontend/src/views/devices/DevicesView.vue` en `DeviceDetailView.vue`: laatste meting, commando's, logs live.
  - Er zijn nog geen tabs en geen grafiekcomponent (`components/ui/`: alert, badge, button, card, dialog, …).
- **Ontwerp**: `.docs/ontwerp/03-hardware-en-koppeling.md` ("OTA valt buiten de PoC") en
  `08-randvoorwaarden-en-scope.md` (OTA buiten scope). Beide worden in fase 3 bijgewerkt.
- **Gerelateerd**:
  - open vragen `.docs/open-vragen/ota-via-backend.md` en `rondje-log-op-sd-of-flash.md`;
  - todo `.todos/firmware/hardware-onderdelen-kiezen.md`, die achterhaald is door `componenten.md` (afsluiten in
    fase 3).

## Gewenste situatie

- **Flow**: geen speler-stroom. Dit is de beheerdersstroom "controller instellen en bijwerken" op #9 Apparaten.
- **Regels**:
  - `live` stopt altijd vanzelf (hooguit 300 s), ook als de backend wegvalt.
  - `live` tijdens een OTA-update wordt gepauzeerd.
  - Live data wordt nooit opgeslagen.
  - De gewone telemetrie blijft elke 10 s en wordt wel opgeslagen.
- **Datamodel**: `devices.ip` en `devices.reset_reason` (uit het laatste `info`-bericht). `latency_ms` wordt
  berekend uit `acked_at - created_at` en niet opgeslagen.
- **UI**: #9 Apparaten, de detailpagina met de tabs **Overzicht** (wat er nu is, plus IP, opstartreden en een melding
  bij een rollback) en **Live** (grafiek, start en stop, duur en frequentie, ping met ms).

## Buiten scope

- OTA via de backend of de app: open vraag `ota-via-backend.md`.
- Sensoren, camera, SD-kaart en led-ring: sprint 7. Waar het rondje-log komt: open vraag
  `rondje-log-op-sd-of-flash.md` (sprint 6).
- BLE-instellen blijft uit (besluit ontwerp).
- Live zetten in productie (`DEPLOY_ENABLED=false`).

## Werkafspraken (gelden voor elke fase)

Gelijk aan [sprint 2](../sprint-2-speelveld-kaart/bouwplan.md#werkafspraken-gelden-voor-elke-fase), inclusief de
verbeteringen uit dat sprintverslag (doc-index en UI-componenten in het fundament, getallen narekenen), met deze
wijzigingen:

- **Git:** `sprint/4-communicatie`; tracks op `sprint-4/fase-<n>-<track>`.
- **Gedeelde bestanden** (alleen in fundament of integratie), bovenop de lijst van sprint 2:
  - `contract/messages.json`, `backend/app/iot/contract.py`, `backend/tests/test_contract.py`;
  - `firmware/lib/contract/**`, `firmware/test/test_contract/**`;
  - `backend/app/schemas/device.py`, `frontend/src/types/schema.d.ts`;
  - `frontend/src/components/ui/**`, `frontend/package.json`.
- **Firmware** volgt de skills `esp32-development` en `device-koppeling`:
  - Na elke firmwarewijziging: `pio run -e dev`, `pio run -e prod` en `pio test -e native` (vanuit `firmware/`;
    `pio` staat in `~/.platformio/penv/bin/`). Vanaf fase 2 ook `pio run -e ota`.
  - De flash mag niet boven 85 % van een app-partitie komen. Na het verbinden blijft minstens 50 KB interne heap vrij.
  - Modules blokkeren nooit: `begin()` plus `maintain()` op `millis()`.
- **Agents flashen niet**, ook niet via OTA. De gebruiker flasht en test op de FireBeetle met een checklist van de
  leider. Een fase die de firmware verandert, eindigt met die checklist.
- **Simulator eerst:** elk nieuw commando of bericht werkt in `tools/simulate_device.py` voordat de gebruiker
  flasht.
- **Geheimen:** `OTA_PASSWORD` staat alleen in de `.env` in de projectroot (niet in git) en in de NVS van het
  apparaat. Nooit in code, `platformio.ini`, docs of logs.

## Besluiten (afgestemd met de gebruiker)

- **Bord**: DFRobot FireBeetle 2 ESP32-S3-U, N16R8: 16 MB flash (QIO) en 8 MB octale PSRAM (`qio_opi`). Het vervangt
  `esp32dev` in alle ESP32-omgevingen.
- **Flash-indeling** (eigen `firmware/partitions_16MB.csv`, nagerekend: samen precies 16 MB):

  | Naam | Type | Offset | Grootte |
  | :--- | :--- | :--- | :--- |
  | nvs | data/nvs | 0x9000 | 0x5000 (20 KB) |
  | otadata | data/ota | 0xE000 | 0x2000 |
  | app0 | app/ota_0 | 0x10000 | 0x600000 (6 MB) |
  | app1 | app/ota_1 | 0x610000 | 0x600000 (6 MB) |
  | spiffs | data/spiffs (LittleFS) | 0xC10000 | 0x3E0000 (~3,9 MB) |
  | coredump | data/coredump | 0xFF0000 | 0x10000 (64 KB) |

  NVS staat op de standaardplek. De label `spiffs` is wat `LittleFS.begin()` standaard zoekt.
- **Live data**: het commando `live` (`seconds` 0–300, standaard 60, waarbij `0` stopt; `rate_hz` 1–10, standaard 5)
  stuurt metingen naar het nieuwe topic `live` (QoS 0, niet retained). De backend slaat ze niet op en geeft ze alleen
  door aan de WebSocket.
- **Ping**: het commando `ping` zonder argumenten. De controller antwoordt meteen met een ack. De backend berekent
  `latency_ms` (`acked_at - created_at`, in `CommandRead`).
- **OTA**: met PlatformIO/ArduinoOTA in het thuisnetwerk, in `dev` en `prod`. Er is één update-route; ArduinoOTA is
  die route (geen tweede route via de backend in deze sprint). Een nieuwe omgeving `[env:ota]` (extends `dev`,
  `upload_protocol = espota`) uploadt naar `<device_id>.local` met het wachtwoord uit `${sysenv.OTA_PASSWORD}`.
- **Agents en OTA**: agents flashen ook niet via OTA. De gebruiker beslist na deze sprint, met ervaring, of agents
  naar het dev-bord mogen uploaden (verbetervoorstel in het sprintverslag).
- **Sprintvolgorde**: deze sprint is ingevoegd vóór het verhaal. De oude sprints 4–6 zijn nu 5–7 en de plakken zijn
  doorgenummerd (10–12 zijn nieuw). Sprint 3 staat er los van.

## Stand na fase 1 (Fundament: bord en contract) – klaar

- **Besluiten (met de gebruiker)**:
  - `appcreator flash --env ota` moet werken zonder `export`. `[env:ota]` leest `OTA_PASSWORD` en `OTA_HOST` daarom
    via een `extra_scripts`-script (`firmware/scripts/ota_env.py`) uit de `.env` in de projectroot. Een
    shellvariabele gaat voor. (herzien in fase 1; geldt voor track A)
  - `appcreator flash` draait `pio run -e <env> -t upload [--upload-port <port>]`, dus `--env ota --port <host>.local`
    werkt ook.
- **Datamodel**: migratie `0004_device_ip_reset_reason` (down: `0003_yard_feature_locked`) met `devices.ip`
  String(45) en `devices.reset_reason` String(16), beide nullable. De backend past hem bij het starten vanzelf toe
  (`run_migrations()`).
- **Firmware**:
  - `firmware/platformio.ini`:
    - `[esp32]`: board `dfrobot_firebeetle2_esp32s3`, `board_upload.flash_size = 16MB`, `memory_type = qio_opi`,
      `board_build.partitions = partitions_16MB.csv`;
    - de build-flags `BOARD_HAS_PSRAM`, `ARDUINO_USB_CDC_ON_BOOT=1`, `BOARD_NAME="firebeetle2-esp32s3"` en
      `LED_PIN=21`;
    - de led-pin komt uit de variant `dfrobot_firebeetle2_esp32s3/pins_arduino.h` (`LED_BUILTIN = D13 = 21`). Let
      op: `GDI_BLK` gebruikt ook 21; dat botst pas bij een GDI-display.
  - `firmware/partitions_16MB.csv`, zoals in de besluiten.
  - `main.cpp` stuurt `psram_free` mee.
  - De build: dev 13,9 % flash (875 KB van 6 MB) en 14,7 % RAM; prod 13,4 % en 14,2 %.
  - `firmware/lib/contract/`:
    - de constanten `KIND_LIVE`, `CMD_PING`, `CMD_LIVE`, `LIVE_*`, `ERROR_BUSY` en `RESET_*`;
    - `buildLive`, en `buildInfo(..., ip = nullptr, resetReason = nullptr)`, waarbij een leeg veld wegblijft;
    - `Command.liveSeconds`/`liveRateHz`, en `parseCommand` voor `ping` en `live`;
    - 10 native tests.
  - `commands.cpp` acked `ping` en `live`; `live` logt alleen "nog niet gebouwd".
  - **Voor track A:** `mqtt_link.cpp` `onConnected()` gebruikt `char payload[96]` voor `status` en `info`. Een `info`
    met `ip` en `reset_reason` (~130 B) past daar niet in. Vergroot hem (bijv. 192) en controleer de return van
    `buildInfo`.
- **Contract** (`contract/messages.json`, versie 1):
  - topic en bericht `live`;
  - `info.ip` en `info.reset_reason`, met een lijst `reset_reasons` (8 codes);
  - de commando's `ping` en `live`;
  - de foutcode `busy`.
- **Backend**:
  - `app/iot/contract.py`:
    - `KIND_LIVE` staat in `DEVICE_KINDS` en `DEVICE_MESSAGES`. Daardoor abonneert `broker.py` al op
      `devices/+/live` en krijgen nieuwe apparaten de ACL;
    - `Live` is een eigen klasse (geen `Telemetry`);
    - `PingArgs`, `LiveArgs`, `RESET_REASONS` en `ERROR_BUSY`;
    - `Info.reset_reason` is `str` (max 16), geen Literal, zodat een onbekende reden het `info`-bericht niet afkeurt.
  - `handlers.py` geeft `live` nu door als event zonder `data`. Track B vult het event aan, net als `ip` en
    `reset_reason` bij `info` en de ACL's van bestaande apparaten.
- **API**:
  - `DeviceRead.ip` en `reset_reason`;
  - `CommandRead.latency_ms` (computed, afgerond op hele ms, `None` zonder ack, readonly in de OpenAPI).
- **Frontend**:
  - shadcn-vue `tabs` en `chart` in `components/ui/`, met `@unovis/vue@^1.7.1` en `@unovis/ts@^1.7.1`;
  - de WebSocket-eventtypes staan in `frontend/src/types/device.ts` (via `@/types`): `ResetReason`, `LiveEvent`,
    `InfoEvent`, `Device.ip`/`reset_reason` en `DeviceCommand.latency_ms`. Een onbekende `reset_reason` toont als
    "Onbekend";
  - `schema.d.ts` is opnieuw gegenereerd;
  - `DeviceDetailView.vue` heeft `data-socket-status` (`open`/`closed`) op de root-div.
- **Testhulpen**:
  - `backend/tests/factories.py`: `info_payload(**overrides)` (een veld weglaten met `ip=UNSET`) en
    `live_payload(**overrides)` (geeft bytes);
  - `frontend/src/test/fixtures/device.ts`: `makeDevice`, `makeCommand`, `makeLiveEvent` en `makeInfoEvent`;
  - nieuw `backend/tests/test_device_schemas.py` (van het fundament).
- **Controles** (op `60632f5`, door de leider herhaald):
  - pytest: 436 geslaagd, 3 overgeslagen;
  - ruff schoon;
  - lint en build geslaagd;
  - vitest 342 geslaagd;
  - `pio test -e native` 10/10;
  - `pio run -e dev` en `pio run -e prod` geslaagd.
- **Bugfixes** (leider, tijdens stop 1):
  - `1d15065`: `mqtt_link.cpp` gaf het CA-certificaat ook mee bij `mqtt://`. esp-mqtt in IDF 4.4 weigert dat als
    configconflict, waardoor `esp_mqtt_client_init` `NULL` gaf en de controller nooit verbond.
  - Nu gaat het certificaat alleen mee bij `mqtts://`/`wss://` (`isSecureUri`), en een mislukte init logt
    `LOG_ERROR`.
- **Hardware geverifieerd** (stop 1, 2026-10-29):
  - De FireBeetle flasht via `appcreator flash --port /dev/cu.usbmodem2101`. De eerste keer pakte PlatformIO de
    Bluetooth-poort; een datakabel en BOOT+RST losten het op.
  - Hij is ingesteld als `firebeetle`, staat online en stuurt telemetrie: heap ~280 KB, `psram_free` 8,37 MB,
    rssi −72.
- **Todo's**: nieuw `.todos/.claude/skills/skills-flash-indeling-firebeetle-bijwerken.md` (de skills noemen nog
  `min_spiffs.csv`).
- **Nog open**: `docs/onderdelen/firmware.md` noemt nog `min_spiffs.csv` (→ track A). De hardwaretest door de
  gebruiker (stop 1) volgt.

## Stand na fase 2 (Tracks) – klaar

- **Besluiten** (herzien in fase 2):
  - `OTA_HOST` is verplicht bij een OTA-upload; er is geen standaardhost, want het script weet niet welk apparaat
    bedoeld is. `provision_device.py` print na het instellen de regel `OTA_HOST=<id>.local`. `--upload-port` gaat voor
    `OTA_HOST`.
  - `platformio.ini` gebruikt geen `${sysenv…}`. `scripts/ota_env.py` (pre-script) zet zelf `UPLOAD_PORT` en
    `UPLOAD_FLAGS`.
  - Rollback: de 120 s tellen alleen bij onafgebroken wifi.
  - `esp_reset_reason` EXT (de resetknop) wordt `power_on`.
  - De ACL-aanvulling draait bij elke (her)verbinding met de broker, niet alleen bij het opstarten.
  - `reset_reason` `deep_sleep` toont als "Wakker uit diepe slaap" (keuze track C).
- **Firmware** (track A, `firmware/src/`):
  - `live_stream`: `start`, `stop`, `pause`, `resume`, `active`, `maintain`. Stuurt `heap`, `psram_free`, `rssi` en
    `chip_temp_c`, en stopt vanzelf.
  - `time_sync`: NTP in CET/CEST.
  - `ota_link`: ArduinoOTA op poort 3232, hostnaam = deviceId, wachtwoord uit NVS `ota_pass`. mDNS start alleen hier;
    `broker_discovery` vraagt `ota_link::mdnsReady()`.
  - `boot_guard`:
    - overschrijft `verifyRollbackLater()` met `true`;
    - keurt de firmware goed zodra MQTT verbonden is, en rolt terug na 120 s wifi zonder MQTT;
    - `BOOT_GUARD_SELFTEST_FAIL`;
    - zet de markering `boot_guard/pending` in NVS, wat `reset_reason` `ota_rollback` geeft.
  - `status_led::Mode::Updating`.
  - `mqtt_link::onConnected`: de buffer is 192 B, de returns worden gecontroleerd, en `info` heeft `ip` en
    `reset_reason`.
  - `DeviceConfig.otaPassword[65]`; de regelbuffer van `serial_console` is 768 B.
  - `[env:ota]` (`extends = env:dev`, `upload_protocol = espota`, `extra_scripts = pre:scripts/ota_env.py`).
  - De build: dev 14,7 % flash (927 KB) en 15,6 % RAM; prod 14,6 %.
  - Tests: native 13/13 (met `test_provisioning/`).
- **Tools**:
  - `devtools.ota_password()` (max 64 tekens; een omgevingsvariabele gaat voor de `.env` in de root);
  - `provision_device.py` stuurt `ota_password` mee.
  - De simulator:
    - antwoordt op `ping` en `live` (nepwaarden, stopt vanzelf, een nieuw `live` vervangt het lopende);
    - stuurt `info` met `ip` (LAN-IP) en `reset_reason: power_on`;
    - met `--rollback` stuurt hij `ota_rollback`.
- **Backend** (track B):
  - `handlers.py`:
    - `Live` gaat na validatie alleen naar `hub.publish`, zonder query of commit;
    - `Info` slaat `ip` en `reset_reason` op zoals ze in het laatste bericht staan (ontbreken = `None`).
  - `dynsec.device_acls()`.
  - `service.sync_device_roles()` draait via `Broker(on_connected=…)` na elke (her)verbinding; "already exists" wordt
    genegeerd.
  - Nieuwe tests: `test_live.py`, `test_dynsec_sync.py` en uitbreidingen in `test_devices.py`.
- **WebSocket-events**:
  - `live`: `{type, device_id, at, uptime_ms, data:{heap, psram_free, rssi, chip_temp_c}}`;
  - `info`: `{type, device_id, at, firmware, board, ip|null, reset_reason|null}`;
  - `ack`: `{type, command_id, name, ok, error}`.
- **Frontend** (track C):
  - `DeviceDetailView.vue`: tabs Overzicht en Live (`?tab=live`, met push, zodat terug en vooruit werken);
    `unmount-on-hide=false`.
  - `components/devices/DeviceInfoCard.vue`, `LivePanel.vue` en `LiveChart.vue` (unovis, één lijn in
    `var(--highlight)`).
  - Een ack van `live` of `ping` geeft geen toast.
  - Hulpartikel `content/help/apparaten/live-en-bijwerken.md`; `apparaat.md` is bijgewerkt.
- **Bugfixes**: `test_migrations.py` verwacht head `0004_device_ip_reset_reason` (`3e08cf5`, leider). De test werd
  stil overgeslagen zonder `TEST_DATABASE_URL`.
- **Controles na het mergen** (`5e3ca47`):
  - pytest: 463 geslaagd, 3 overgeslagen (de migratietests zonder `TEST_DATABASE_URL`, apart groen gedraaid);
  - ruff schoon;
  - lint, build en vitest (364) geslaagd;
  - `pio run` dev, prod en ota geslaagd; native 13/13.
- **Nog open** (→ fase 3):
  - `docs/beheer.md` "Firmware bijwerken via OTA" en `docs/configuratie.md` (`OTA_PASSWORD`, `OTA_HOST`,
    `BOOT_GUARD_SELFTEST_FAIL`);
  - de ontwerpdocs;
  - e2e met de simulator;
  - de fixtures vergelijken met echte events;
  - de checklist voor de gebruiker (stop 2).
  - Voorstellen voor gedeelde testhulpen in sprint 7: `test/unovisStub.ts`, `makeAckEvent`, chart-tokens.

## Stand na fase 3 (Integratie) – klaar

- **Besluiten** (herzien in fase 3):
  - Foutcodetabel: bij 404 en 503 ziet de gebruiker **niet** de backend-`detail`, maar een frontendtekst
    (`useApiError` toont nooit de `detail`). Dat geldt voor 404 (`STATUS_MESSAGES[404]`) en 503 (eigen tekst).
  - Firmwareversie van deze sprint: **0.2.0** (`99089fb`).
- **Tools**: `simulate_device.py --clear-retained` wist de retained `status`/`info` (met de test
  `backend/tests/test_simulator.py`).
- **Frontend**:
  - `frontend/src/test/fixtures/device.ts` heeft `EVENT_AT`: socket-events gebruiken `+00:00`, REST gebruikt `Z`;
  - `LivePanel.vue` heeft `data-rate` op `live-rate`.
- **E2E**:
  - `frontend/playwright.config.ts`: de e2e-backend draait met `MQTT_ENABLED` tegen de lokale broker;
  - `frontend/e2e/support/simulator.ts` start de simulator `e2e-sim`;
  - `frontend/e2e/devices-live.spec.ts` heeft 6 tests: live 5 Hz (≥ 15 punten, ≥ 3/s), stop, ping, rollback en
    fouten;
  - in `afterAll` worden de simulator, de retained berichten en het apparaat opgeruimd.
- **Docs**:
  - `docs/beheer.md`: "Firmware bijwerken via OTA";
  - `docs/configuratie.md`: `OTA_PASSWORD`, `OTA_HOST`, `FIRMWARE_VERSION` en `BOOT_GUARD_SELFTEST_FAIL`;
  - `docs/testen.md`, `docs/onderdelen/koppeling.md` en `tools/README.md`.
- **Ontwerp**: `03`, `04`, `06` (#9) en `08` zijn bijgewerkt; `knop-op-controller.md` wijst naar `componenten.md`.
- **Bugfixes** (leider, tijdens stop 2):
  - `b964336`: de USB-CDC-ontvangstbuffer van 256 naar 1024 B. Het instelbericht met het OTA-wachtwoord paste er niet
    in, waardoor `provision_device.py` "geen antwoord" kreeg.
  - `fb9510b`: `ota_env.py` haalt `--debug` weg bij espota. Anders printte espota het OTA-wachtwoord in de uitvoer.
- **Hardware geverifieerd** (stop 2, 2026-10-29, door de gebruiker op de FireBeetle):
  - live 5 Hz met grafieken; ping 27–133 ms;
  - OTA naar 0.2.0 via `appcreator flash --env ota` (na toestemming voor "Lokaal netwerk" in macOS);
  - rollback met `BOOT_GUARD_SELFTEST_FAIL` (0.3.0 afgewezen na 120 s, terug naar 0.2.0);
  - na broker uit en aan verbindt hij vanzelf opnieuw.
- **Controles** (fase-agent op `247ad80`):
  - pytest: 464 geslaagd (+ migraties 4/4);
  - ruff schoon;
  - lint en build geslaagd; vitest 3× 364;
  - e2e 3× 10/10.
- **Todo's**: nieuw `.todos/frontend/e2e/eigen-broker-voor-e2e.md`; opgelost
  `.todos/firmware/hardware-onderdelen-kiezen.md`.
- **Nog open**: de documentatie-agent (afsluiten), het sprintverslag.

## Fase 1 – Fundament: bord en contract (sequentieel)

**Doel**: de huidige firmware draait op de FireBeetle, en het contract voor live, ping en `info` ligt vast op alle
plekken, zodat de tracks er tegelijk op kunnen bouwen.

- **Bord** (`firmware/platformio.ini`, `firmware/partitions_16MB.csv`):
  - `board = dfrobot_firebeetle2_esp32s3`, `board_upload.flash_size = 16MB`,
    `board_build.arduino.memory_type = qio_opi`, `board_build.partitions = partitions_16MB.csv`;
  - build-flags `-D BOARD_HAS_PSRAM`, `-D ARDUINO_USB_CDC_ON_BOOT=1`, `BOARD_NAME="firebeetle2-esp32s3"`,
    `LED_PIN=21`;
  - de led-pin controleren in het schema van DFRobot (wiki-pagina DFR0975) en vastleggen in de "Stand na fase 1";
  - het commentaar bovenin bijwerken;
  - `TELEMETRY_INTERVAL_MS` blijft 10000;
  - `psram_free` toevoegen aan de telemetrie in `main.cpp`.
- **Contract** (skill `device-koppeling`; alleen toevoegingen, dus `version` blijft 1):
  - commando `ping` (geen args);
  - commando `live`: `seconds` int 0–300, standaard 60; `rate_hz` int 1–10, standaard 5;
  - topic `live`: `device_to_backend`, qos 0, retain false, "Live metingen tijdens `live`, niet opgeslagen";
  - bericht `live` = `{v, uptime_ms, data}` (zelfde vorm als telemetry);
  - `info` krijgt de optionele velden `ip` (string) en `reset_reason` (string, een van `power_on`, `software`,
    `panic`, `watchdog`, `brownout`, `deep_sleep`, `ota_rollback`, `unknown`).
- **Overal tegelijk** (de contractbestanden zijn van het fundament):
  - `firmware/lib/contract/`: `buildLive`, `buildInfo` met `ip`/`reset_reason`, en `Command` met `liveSeconds`,
    `liveRateHz` en `parseCommand` voor `ping`/`live`, met native tests in `firmware/test/test_contract/`;
  - `backend/app/iot/contract.py`: `Live`, `PingArgs`, `LiveArgs`, de velden in `Info`, `KIND_LIVE`;
  - `backend/tests/test_contract.py`.
- **Firmware-minimum** zodat de bestaande firmware niet breekt: `commands.cpp` acked `ping` en (voorlopig) `live`
  zonder verdere actie. De echte werking bouwt track A.
- **Datamodel** (Alembic-migratie, skill `database-architect`): `devices.ip` (string(45), nullable) en
  `devices.reset_reason` (string(16), nullable) in `backend/app/models/device.py`. Zo blijven ze na het herladen
  zichtbaar. `handlers.py` vult ze bij `info` (dat doet track B; het fundament maakt alleen de kolommen).
- **Backend-schema** (`backend/app/schemas/device.py`):
  - `CommandRead.latency_ms: int | None` (computed field, `None` zolang er geen ack is);
  - `DeviceRead` krijgt `ip` en `reset_reason`.
  - Daarna `npm run generate:types`.
- **Frontend**: shadcn-vue `tabs` en `chart` (unovis, met `@unovis/vue`) installeren in `components/ui/`. `chart` is in
  sprint 7 ook nodig voor de kalibratie.
- **Docs-index**: de regels voor eventuele nieuwe docs komen nu in `docs/README.md`. Er zijn geen nieuwe docs
  gepland: de bestaande `docs/onderdelen/firmware.md`, `koppeling.md`, `beheer.md` en `configuratie.md` worden
  bijgewerkt.
- **Foutcodetabel** (de enige bron, ook voor tests en e2e):

  | Endpoint / bericht | Fout | Gevolg | Wat de gebruiker ziet |
  | :--- | :--- | :--- | :--- |
  | `POST /devices/{id}/commands` | onbekend apparaat | 404 | backend-`detail` |
  | idem | onbekend commando of args buiten de grenzen (`live` `seconds` > 300, `rate_hz` 0) | 422 | frontend-tekst "Ongeldige instelling" via `messages` |
  | idem | broker onbereikbaar | 503 | backend-`detail` |
  | `cmd` op het apparaat | ongeldige args die de backend toch doorliet | ack `ok=false`, `invalid_args` | foutstatus bij het commando |
  | `live` terwijl OTA bezig is | – | ack `ok=false`, nieuwe foutcode `busy` | "De controller is bezig met bijwerken" |

  De foutcode `busy` komt er in het fundament bij in `errors` van het contract.
- **Realtime per stap**:

  | Stap | Event | Zender | Afhandeling |
  | :--- | :--- | :--- | :--- |
  | grafiek beweegt | WebSocket `{type: "live", device_id, uptime_ms, data}` | `handlers.py` (track B) | Live-tab (track C) |
  | ping-resultaat | `{type: "ack", command_id, ok}` en dan `GET /devices/{id}/commands` voor `latency_ms` | bestaand | Live-tab |
  | versie en rollback | `{type: "info", firmware, board, ip, reset_reason}` | bestaand, velden uitgebreid | Overzicht-tab |

  De detailpagina heeft `data-socket-status` (bestaat dat nog niet, dan in het fundament toevoegen).
- **Gedeelde testhulpen**:
  - `backend/tests/factories.py` krijgt een helper voor een `live`- en een `info`-payload;
  - de getypte frontend-mocks in `frontend/src/test/` krijgen een `LiveEvent` en een `InfoEvent` met `reset_reason`.
- **Navigatie**: geen nieuwe routes. De tabs staan op de bestaande route `/apparaten/:deviceId`. De actieve tab komt
  als query `?tab=live`, zodat een link er direct naartoe kan.
- **Controles**: alle werkafspraken. Daarnaast `pio run -e dev`/`-e prod` op het nieuwe bord, met flash en RAM in het
  faseverslag.
- **Stop voor de gebruiker** (de leider vraagt dit en wacht):
  1. Sluit de FireBeetle aan via USB-C en draai `appcreator flash`. Na de eerste keer met een nieuwe flash-indeling
     moet je misschien eerst `pio run -e dev -t erase` doen. Lukt uploaden niet, houd dan BOOT ingedrukt en druk op
     RST.
  2. Draai `backend/.venv/bin/python tools/provision_device.py --name "FireBeetle"`.
  3. In `appcreator dev` zie je `[esp32] === QuestGame firmware … (firebeetle2-esp32s3) ===`, "WiFi verbonden" en
     "MQTT verbonden".
  4. Op #9 Apparaten staat het apparaat online, met elke 10 s een meting (`heap`, `rssi`, `psram_free` > 7 MB).
  5. `blink` laat de led knipperen, en het commando krijgt status "bevestigd".
- Te beslissen: niets.

## Fase 2 – Tracks (parallel)

**Doel**: live data, ping, NTP en OTA met rollback, tegelijk in de firmware, de backend en de frontend.

### Track A – Firmware

- Eigendom: `firmware/src/*`, `firmware/platformio.ini`, `firmware/scripts/*`, `firmware/lib/provisioning/**`,
  `firmware/test/test_provisioning/**`, `tools/provision_device.py`, `tools/devtools.py`, `backend/tests/test_devtools.py`,
  `docs/onderdelen/firmware.md` (eigendom herzien in fase 1: `scripts/`, `test_provisioning/` en `devtools.py` erbij)
- **`live_stream`** (nieuwe module):
  - `start(seconds, rateHz)`, `stop()`, `maintain()`;
  - publiceert op `live` `heap`, `psram_free`, `rssi` en `chip_temp_c` (`temperatureRead()`);
  - stopt vanzelf na `seconds`, bij `seconds: 0` en bij verlies van MQTT;
  - `pause()` en `resume()` voor OTA.
- **`commands.cpp`**:
  - `ping` → meteen een ack;
  - `live` → `live_stream::start` (ack `busy` tijdens OTA).
- **`time_sync`** (nieuwe module): NTP via `configTzTime` (`pool.ntp.org`, `CET-1CEST,M3.5.0,M10.5.0/3`) na wifi;
  `time_sync::synced()` en de logregel "Tijd gelijkgezet".
- **`ota_link`** (nieuwe module):
  - ArduinoOTA met hostnaam `deviceId` en het wachtwoord `DeviceConfig.otaPassword`; zonder wachtwoord staat OTA
    uit, met een waarschuwing in de log;
  - mDNS komt op één plek: `ota_link` start `MDNS.begin`, en `broker_discovery` gebruikt dat in plaats van zelf te
    starten;
  - led-stand `Updating` (nieuwe `status_led::Mode`);
  - de voortgang in de log om de 10 %.
- **`boot_guard`** (nieuwe module), rollback:
  - Na een opstart van een nieuwe OTA-partitie (`esp_ota_get_state_partition` = `ESP_OTA_IMG_PENDING_VERIFY`) is de
    firmware pas goed (`esp_ota_mark_app_valid_cancel_rollback`) zodra MQTT verbonden is.
  - Is er wel wifi maar binnen 120 s geen MQTT, dan volgt `esp_ota_mark_app_invalid_rollback_and_reboot()`.
  - Zonder wifi wordt er niets beslist.
  - `BOOT_GUARD_SELFTEST_FAIL=1` markeert nooit als goed (voor de test).
  - De reden van de vorige opstart (`esp_reset_reason`, plus de rollback-markering uit NVS) gaat naar `reset_reason`
    in `info`.
- **`DeviceConfig`**:
  - `otaPassword[65]`, optioneel, met parse en native test in `lib/provisioning/`;
  - `serial_console`/`config_store` slaan het op;
  - `provision_device.py` stuurt `ota_password` uit `OTA_PASSWORD` in de `.env` in de projectroot (via `devtools`)
    en waarschuwt als het ontbreekt.
- **`devtools.py`**: `ota_password()` leest `OTA_PASSWORD` uit de `.env` in de projectroot (met test in
  `test_devtools.py`).
- **`firmware/scripts/ota_env.py`** (`extra_scripts` van `[env:ota]`): leest `OTA_PASSWORD` en `OTA_HOST` uit de `.env`
  in de projectroot (een shellvariabele gaat voor), zodat `appcreator flash --env ota` werkt zonder `export`.
- **`[env:ota]`** in `platformio.ini`: `extends = env:dev`, `upload_protocol = espota`, `upload_port` uit
  `${sysenv.OTA_HOST}` (standaard `<device_id>.local`), `upload_flags = --auth=${sysenv.OTA_PASSWORD}`.
- **`info`** met `ip` en `reset_reason` in `mqtt_link::onConnected`.
- Tests:
  - native tests voor de parse van `ota_password`;
  - de rest wordt gecompileerd met `dev`, `prod` en `ota`.

### Track B – Backend en simulator

- Eigendom: `backend/app/iot/handlers.py`, `backend/app/iot/dynsec.py`, `backend/app/iot/service.py`,
  `backend/app/iot/broker.py`, `backend/tests/test_devices.py`, `backend/tests/test_live.py`,
  `backend/tests/test_dynsec_sync.py`, `tools/simulate_device.py`, `docs/onderdelen/koppeling.md`
- **`handlers.py`**:
  - `Live` → alleen `hub.publish({type: "live", device_id, at, uptime_ms, data})`, zonder database en zonder commit;
  - `Info` met `ip`/`reset_reason` in het event.
- **`dynsec.py`/`service.py`**:
  - bij het opstarten de rol van elk bestaand apparaat aanvullen met de ACL's voor alle `DEVICE_KINDS` (idempotent;
    "bestaat al" is geen fout);
  - `broker.py` abonneert ook op `devices/+/live` (via `DEVICE_KINDS`).
- **Simulator**:
  - `ping` → een ack;
  - `live` → `live`-berichten op `rate_hz` met nepwaarden (heap rond 250k, rssi rond −60, chiptemperatuur rond 40),
    die vanzelf stoppen;
  - `info` met `ip` en `reset_reason: "power_on"`;
  - optie `--rollback` stuurt `reset_reason: "ota_rollback"`.
- Tests:
  - live wordt doorgegeven en niet opgeslagen;
  - `latency_ms`;
  - de rollen worden aangevuld;
  - foutcodes volgens de tabel in fase 1.

### Track C – Frontend

- Eigendom: `frontend/src/views/devices/*`, `frontend/src/components/devices/*`,
  `frontend/src/composables/useDeviceStream.ts`, `frontend/src/content/help/apparaten/*`
- **`DeviceDetailView.vue`**: tabs **Overzicht** en **Live** (`?tab=live`).
- **Overzicht**:
  - IP en opstartreden (Nederlands: "Normaal aangezet", "Herstart door software", "Vastgelopen", "Watchdog",
    "Te lage spanning", "Teruggezet na mislukte update", "Onbekend");
  - bij `ota_rollback` een waarschuwing "De laatste update startte niet goed op; de vorige versie draait weer".
- **Live** (`components/devices/LiveChart.vue`, `LivePanel.vue`):
  - kies duur (30/60/120/300 s) en frequentie (1/2/5/10 Hz), met "Start" en "Stop";
  - een lijngrafiek met de laatste 60 s per meting (heap/PSRAM in KB, RSSI in dBm, temperatuur in °C, aparte
    assen of kleine grafieken per meting);
  - de werkelijke frequentie (berichten per seconde);
  - "Ping" toont de laatste vijf vertragingen in ms;
  - offline → knoppen uit, met "De controller is niet verbonden".
- `data-socket-status` blijft werken; tests wachten daarop, niet op vaste tijden.
- Hulpartikel `frontend/src/content/help/apparaten/live-en-bijwerken.md`: live meekijken, ping, en wat een rollback
  betekent.
- Tests: componenttests met getypte mocks voor live-events, ping en de rollbackmelding.

## Fase 3 – Integratie (sequentieel)

**Doel**: tracks samenvoegen, de keten testen met de simulator en daarna met de echte controller, en het ontwerp en
de docs bijwerken.

- Mergen in stappen: B (backend) → C (frontend) → A (firmware), met de controles na elke stap.
- `npm run generate:types` en de frontend-mocks vergelijken met echte responses van de backend en de simulator.
- **E2E met de simulator** (`tools/simulate_device.py` tegen de testbackend op 8210/5310):
  1. Apparaat online → tab Live → Start (5 Hz, 30 s) → de grafiek krijgt punten (≥ 3 per seconde) → stopt vanzelf.
  2. Ping → een vertraging in ms.
  3. Simulator met `--rollback` → de melding op Overzicht.
  4. Fouten volgens de foutcodetabel in fase 1.
- **Ontwerp bijwerken**:
  - `03-hardware-en-koppeling.md`: de sectie Updates (PlatformIO-OTA met rollback), de microcontroller in de
    hardware-tabel (FireBeetle) en de nieuwe commando's/topic;
  - `08-randvoorwaarden-en-scope.md`: OTA is niet meer buiten scope;
  - `06-schermen.md` #9: de tabs Overzicht en Live;
  - `04-datamodel.md`: `devices.ip` en `devices.reset_reason`;
  - de todo `.todos/firmware/hardware-onderdelen-kiezen.md` afsluiten (zie `componenten.md`).
- **Docs** (skill `documentatie`):
  - `docs/beheer.md` "Firmware bijwerken via OTA" (en wat te doen bij een rollback);
  - `docs/configuratie.md` `OTA_PASSWORD` en `OTA_HOST`.
- **Checklist voor de gebruiker op de FireBeetle** (de leider vraagt dit en wacht):
  1. Zet `OTA_PASSWORD=<iets langs>` in de `.env` in de projectroot. Daarna `appcreator flash` en opnieuw
     `provision_device.py` (voor het OTA-wachtwoord).
  2. In `appcreator dev`: "Tijd gelijkgezet", "OTA klaar op <device_id>.local", en `info` met `ip` en
     `reset_reason: power_on`.
  3. Tab Live: Start 5 Hz/60 s → de grafiek loopt en stopt na 60 s. Ping < ~200 ms.
  4. Verhoog `FIRMWARE_VERSION` naar `0.2.0`, en draai `cd firmware && OTA_PASSWORD=… pio run -e ota -t upload`. De
     led toont "bijwerken", de controller herstart en de app toont 0.2.0.
  5. Bouw met `-D BOOT_GUARD_SELFTEST_FAIL=1` en upload via OTA. Binnen ~2 min draait 0.2.0 weer, met de melding
     "Teruggezet na mislukte update" in de app.
  6. Wifi-router of `docker compose stop mosquitto` uit en weer aan: de controller komt vanzelf terug.
- De sprint sluit pas als de gebruiker de checklist bevestigt.
