---
onderwerp: Beheer
categorie: beheer
trefwoorden: [beheer, ota, lokaal netwerk, host not found, bluetooth-poort, usb, opstartreden, offline, nieuw wachtwoord, firmware bijwerken, update, rollback, teruggezet, migraties, alembic, beheertaken, onderhoud, database, poorten, problemen, storing, wachtwoord, inloggen, APP_PASSWORD, APP_SECRETS, te veel pogingen, openstreetmap, overpass, traag, code, koppeling, onboarding, meekijken, watch_device, mqtt, kompas, testopdracht, kalibreren, calibrate_compass, ring uitlijnen, align_ring, kompasassen, compass_axes, MAG_AXES, simulator, scenario, logstukken, rondje naspelen, rondjes, sensor_minutes, minuutwaarden, opnieuw berekenen, log vol, storage_full, oranje, open-meteo, log komt binnen]
code:
  - backend/app/
bijgewerkt: sprint-6b
---

# Beheer

Taken voor wie de app beheert, en wat te doen bij veelvoorkomende problemen. Elke nieuwe beheertaak of elk nieuw CLI-commando komt in deze tabel (skill `documentatie`).

## Beheertaken

| Taak | Hoe | Wie |
| :--- | :--- | :--- |
| Poorten bekijken of een nieuw poortblok kiezen | `appcreator ports` / `appcreator ports --reassign` | ontwikkelaar |
| Database starten | `docker compose up -d postgres` | ontwikkelaar |
| Database bijwerken (migraties) | Gaat vanzelf bij het starten van de backend (`run_migrations()` in `backend/app/db/migrations.py`, Alembic `upgrade head`). Een database uit sprint 1 krijgt eerst `0001_baseline`. Nieuwe migratie: `cd backend && .venv/bin/alembic revision --autogenerate -m "<wat>"` en nalezen | ontwikkelaar |
| Migraties testen | `TEST_DATABASE_URL=postgresql+asyncpg://…/questgame_<naam>_test .venv/bin/pytest tests/test_migrations.py` (de naam moet "test" bevatten; de database wordt leeggemaakt) | ontwikkelaar |
| Database leegmaken (ontwikkeling) | `docker compose down -v` (verwijdert alle gegevens) | ontwikkelaar |
| Firmware op een ESP32 zetten | `appcreator flash` (`--env prod` voor productie, `--port /dev/cu.usbmodem…` als hij de verkeerde poort kiest) | ontwikkelaar |
| Firmware bijwerken via wifi (OTA) | Zie [Firmware bijwerken via OTA](#firmware-bijwerken-via-ota) | ontwikkelaar |
| Apparaat instellen of opnieuw instellen | `backend/.venv/bin/python tools/provision_device.py --name "<naam>"` of `--device-id <id>`; met `--code 3751` zet het script daarna ook de code om mee in te loggen (een code die al bij een ander apparaat hoort, stopt het script vóór het instellen) | ontwikkelaar |
| Code van een communicator kiezen of wissen | #9 Apparaten, blok Koppeling, of `PUT /api/v1/devices/<id>/login-code` met `{"login_code": "3751"}` (`null` wist). Precies 4 cijfers, uniek over apparaten | beheerder |
| Communicator ontkoppelen | #9 Apparaten, of `POST /api/v1/devices/<id>/unlink`: de kop gaat op `unlinked`; de code en de gegevens van de speler blijven | beheerder |
| Onboarding opnieuw starten | #8 Instellingen, of `POST /api/v1/player/reset-onboarding`: wachters, meters, berichten en opdrachten weg, energie 5, communicator ontkoppeld; de code blijft. Zie [Onboarding](onderdelen/onboarding.md) | beheerder |
| Kompasstand kiezen | #9 Apparaten, kaart Kompas, of `PUT /api/v1/devices/<id>/compass` met `{"mode": "off" \| "north" \| "quest"}`. De backend publiceert het topic `compass` retained. Zie [Kompas](onderdelen/kompas.md) | beheerder |
| Testopdracht geven of stoppen | #9 Apparaten, kaart Kompas, of `POST /api/v1/player/test-quest` met `{"place_id": 4, "radius_m": 10}` (straal 5–30). Een open opdracht (bijv. de onboardingopdracht) wordt `cancelled`; "Onboarding opnieuw starten" maakt die weer aan. Stoppen: `DELETE /api/v1/player/test-quest` | beheerder |
| Kompas kalibreren | #9 Apparaten, kaart Kompas, of het commando `calibrate_compass` (`seconds` 10–60, standaard 20); draai de communicator in rondjes en achtjes. Het resultaat staat in de log en bij het onderdeel Kompas ("gekalibreerd") | beheerder |
| Ring uitlijnen (na het kalibreren, één keer na het inbouwen) | #9 Apparaten, kaart Kompas, "Ring uitlijnen": rechtop houden, de brandende led naar het noorden draaien, "Vastleggen". Zonder app: `… watch_device.py cmd <id> align_ring --args '{"step": "start"}'` en daarna `confirm` of `cancel`. Bij het onderdeel Kompas staat dan "gekalibreerd en uitgelijnd" | beheerder |
| Kompasassen meten (als de naald bij kantelen wegloopt) | `backend/.venv/bin/python tools/compass_axes.py <id>` (60 s; `--seconds`, `--save <bestand>`, `--input <bestand>`). Draai de communicator ondertussen langzaam rond en kantel hem in alle richtingen. De tool print de regel `MAG_AXES` voor `firmware/src/pins.h`, of waarom er geen uitkomst is (te weinig bewogen, kalibratie twijfelachtig). Na een nieuwe `MAG_AXES`: firmware via OTA en de ring opnieuw uitlijnen | ontwikkelaar |
| Meekijken met een apparaat op de broker (logs, `mode`, `compass`), of `mode`, het kompas of een commando sturen zonder backend | `backend/.venv/bin/python tools/watch_device.py <id>` (`--seconds`, `--until`, `--telemetry`), `… mode <id> <mode>`, `… compass <id> off\|north`, `… compass <id> target --lat <graden> --lon <graden> --radius <m>`, `… cmd <id> <naam> --args '<json>'`, `… ack <id> <sessie> <seq>` (logstuk bevestigen), `… signal <id> --color wind`. `mode`, `compass`, `cmd`, `ack` en `signal` omzeilen de database: alleen om te testen. Zie [tools/README.md](../tools/README.md) | ontwikkelaar |
| Een middag naspelen zonder hardware | `backend/.venv/bin/python tools/simulate_device.py --scenario <full\|partial\|first_contact_series\|go_to_place\|no_time>` stuurt een middag als logstukken (tijden in het verleden). `--step N` speelt één stap van `first_contact_series`, `--exit-when-done` stopt als alles bevestigd is, en `--drop-after N` speelt een wegvallende verbinding na (de volgende start gaat verder). Zie [tools/README.md](../tools/README.md) | ontwikkelaar |
| De game doorspelen zonder communicator (alleen lokaal) | `npm run dev`, als beheerder op het controlescherm **Test-modus** rechtsonder (of `?test=1`): aanzetten, koppelen, rondjes en scenario's loggen, offline/online. Zie [Test-modus](onderdelen/test-modus.md) | ontwikkelaar |
| Rondjes bekijken of een rondje opnieuw berekenen | #6 Rondjes en #7 Rondje (**Opnieuw berekenen**), of `POST /api/v1/outings/<id>/evaluate`: meet opnieuw, verandert nooit energie of opdrachten; 409 zolang het rondje `receiving` is. Zie [Rondjes](onderdelen/rondjes.md) | beheerder |
| Minuutwaarden voor #12 opnieuw opbouwen (`sensor_minutes`, bijv. na een fout of een database zonder die tabel) | `cd backend && .venv/bin/python -m app.cli.rebuild_sensor_minutes` (`--device <id>` voor één communicator). Bouwt elke minuut opnieuw uit `log_chunks` met de actieve spelinstellingen; minuten waarvan de logstukken zijn opgeruimd blijven zoals ze zijn | ontwikkelaar |
| Stem opnieuw maken (nieuwe of gewijzigde zin in `phrases`) | `backend/.venv/bin/python tools/make_phrases.py` (macOS; `--only <sleutel>` voor één zin, `--check` meldt ontbrekende WAV's), daarna de WAV's committen. Zie [Stem](onderdelen/stem.md) | ontwikkelaar |
| Zinnen op de communicator zetten | `cd firmware && pio run -e ota -t uploadfs` (via USB: `-e dev`); wist heel LittleFS, ook het continue log: eerst thuis laten synchroniseren tot de logregel "Log: alles bevestigd" | ontwikkelaar |
| Wachtwoord van de app instellen | Lokaal `APP_PASSWORD=<wachtwoord>` in `backend/.env` (leeg = geen inloggen, alleen met `DEBUG` aan); productie: in het GitHub-secret `APP_SECRETS`. Een nieuw wachtwoord logt iedereen uit | beheerder |
| Apparaat terug naar fabrieksinstellingen | `{"factory_reset":true}` in de seriële monitor | ontwikkelaar |
| Broker leegmaken (ontwikkeling) | `docker compose down -v`: alle accounts van apparaten zijn weg; stel ze opnieuw in | ontwikkelaar |

## Wachtwoord van de app (`APP_PASSWORD`)

De app staat achter één wachtwoord, zonder accounts. Na inloggen krijgt de browser een sessiecookie dat 30 dagen geldig is.

- **Lokaal:** zet `APP_PASSWORD=<wachtwoord>` in `backend/.env` en herstart de backend. Leeg laten mag alleen met
  `DEBUG=true`; dan staat het inloggen uit. De tools (`tools/provision_device.py`, `tools/simulate_device.py`) lezen
  hetzelfde wachtwoord uit de omgeving of uit `backend/.env`, en loggen daarmee zelf in.
- **Productie:** het wachtwoord staat in het GitHub-secret `APP_SECRETS`. Dat is één secret met regels
  `KEY=waarde`, die de pipeline (`.github/workflows/deploy.yml`) achter `deploy/app.env` plakt. Zet er een regel
  `APP_PASSWORD=<wachtwoord>` in, bijvoorbeeld met `gh secret set APP_SECRETS` (de waarde via stdin). Een secret is
  niet terug te lezen, en `gh secret set` vervangt de hele waarde: neem dus alle bestaande regels opnieuw mee. Het
  nieuwe wachtwoord geldt pas na de volgende deploy (een push naar `main`).
- **Ander wachtwoord:** de sleutel van het sessiecookie is afgeleid van het wachtwoord. Na een wijziging is elk
  bestaand cookie ongeldig, en iedereen moet opnieuw inloggen. Ook een sessie die nog open staat in de browser
  krijgt dan een 401 en gaat naar het inlogscherm.
- **Geen wachtwoord in productie:** `deploy/app.env` zet `DEBUG=false`. Zonder `APP_PASSWORD` stopt de backend
  bij het opstarten met de melding "APP_PASSWORD is leeg terwijl DEBUG uit staat". De container start dan steeds
  opnieuw en de API is niet bereikbaar. Zet het wachtwoord in `APP_SECRETS` en rol opnieuw uit.
- **Te vaak fout:** na 10 foute pogingen binnen een minuut (voor alle clients samen) weigert de backend elke
  poging, ook de goede (429), tot de eerste van die fouten een minuut oud is. Een herstart van de backend wist de
  rem. Hoe het cookie en de rem werken: [Inloggen en sessies](onderdelen/inloggen.md).

## Firmware bijwerken via OTA

| Stap | Hoe |
| :--- | :--- |
| 1. Eenmalig | Zet `OTA_PASSWORD` en `OTA_HOST=<device_id>.local` in de `.env` in de projectroot (zie [configuratie.md](configuratie.md#poorten-env-in-de-projectroot)). Flash één keer via USB (`appcreator flash`) en draai daarna `tools/provision_device.py --device-id <id>`: dat zet het wachtwoord in de NVS van de controller |
| 2. Nieuwe versie | Verhoog `FIRMWARE_VERSION` in `firmware/platformio.ini` |
| 3. Uploaden | `appcreator flash --env ota` (ander apparaat: `--port <id>.local`), of `pio run -d firmware -e ota -t upload` |
| 4. Controleren | De led toont "bijwerken", de controller herstart en #9 Apparaten toont de nieuwe versie |

Is de opstartreden daarna **Teruggezet na mislukte update** (`ota_rollback`), dan kwam de nieuwe versie binnen 120 s niet bij de broker en draait de vorige weer. Kijk in de seriële log (`appcreator dev`) waarom, los het op en upload opnieuw. Hoe de rollback werkt: [Firmware](onderdelen/firmware.md#ota-en-rollback).

## Problemen

| Probleem | Oplossing |
| :--- | :--- |
| `appcreator dev` meldt dat een poort in gebruik is | `lsof -i :<poort>` toont het proces; stop het, of kies een nieuw blok met `appcreator ports --reassign` |
| Apparaat blijft offline | `appcreator dev` toont `[esp32]`: staat er "WiFi verbonden"? Zelfde 2,4 GHz-netwerk als de laptop? Firewall van macOS voor Docker toegestaan? |
| Apparaat offline na **Nieuw wachtwoord** | Klopt: het oude wachtwoord werkt meteen niet meer, dus de broker laat het apparaat niet meer toe. Stel het opnieuw in met `provision_device.py --device-id <id>` (via USB) |
| Geen `[esp32]`-regels in de logs | Alleen `appcreator dev` leest de USB-poort mee; `./dev.sh` doet dat niet |
| Eerste USB-flash: "Could not open port" of een `Bluetooth`-poort | PlatformIO kiest de verkeerde poort. Geef hem mee: `appcreator flash --port /dev/cu.usbmodem…` (`ls /dev/cu.*`). Gebruik een datakabel (geen laadkabel); lukt het nog niet, houd BOOT ingedrukt en druk op RST |
| Opstartreden **Onbekend** na flashen of aansluiten via USB | Normaal: een reset via de USB-poort heeft geen eigen reden in het contract |
| Led knippert snel | Het apparaat is niet ingesteld: draai `tools/provision_device.py` |
| Backend: "Broker weigert de verbinding" | `MQTT_ADMIN_PASSWORD` in `.env` is veranderd na de eerste start van de broker. Zet het oude terug, of `docker compose down -v` en stel de apparaten opnieuw in |
| Berichten van een apparaat worden genegeerd | Andere contractversie (`v`) dan de backend: flash de nieuwe firmware |
| Backend start niet: "APP_PASSWORD is leeg terwijl DEBUG uit staat" | Zet `APP_PASSWORD` (productie: in `APP_SECRETS`), of lokaal `DEBUG=true` |
| Tools geven "Inloggen mislukt" | `APP_PASSWORD` in de omgeving of `backend/.env` is anders dan dat van de draaiende backend |
| "Te veel pogingen, wacht een minuut" bij het goede wachtwoord | De inlogrem staat aan: wacht een minuut, of herstart de backend |
| Speler ziet "Wacht even en probeer het opnieuw" | 10 foute codes binnen een minuut voor díe communicator (andere communicators werken gewoon): wacht een minuut, of herstart de backend |
| Speler: "Deze communicator kennen we niet" | De QR-link wijst naar een `device_id` die niet bestaat: controleer de link (`/c/<device_id>`) op #9 |
| Code klopt maar de vakjes schudden | De communicator heeft nog geen code: kies er een op #9 |
| Communicator piept in plaats van te spreken | De WAV ontbreekt op LittleFS (log `speaker`: "ontbreekt"): zet de zinnen erop met `uploadfs` |
| Kop blijft rood na een goede code | Kijk in de logs of `mode=low_energy` binnenkomt; staat de communicator online? `mode` is retained, dus hij krijgt hem ook na herverbinden |
| "De kaart kon niet worden opgehaald" of het voorstel duurt lang | Overpass is druk (24–37 s is normaal, de backend wacht 60 s). Probeer het later opnieuw; zie [OpenStreetMap](onderdelen/openstreetmap.md) |
| "Het adres kon niet worden gezocht" | Nominatim faalt of is te traag (10 s). Probeer het later opnieuw; de grens kun je ook zonder zoeken tekenen |
| OTA-upload: "geen OTA_HOST" of "geen OTA_PASSWORD" | Zet ze in de `.env` in de projectroot |
| OTA-upload op macOS: "Host … Not Found" of "No route to host" | macOS blokkeert het lokale netwerk voor de terminal of editor: zet die aan bij Systeeminstellingen → Privacy en beveiliging → Lokaal netwerk, en start de terminal opnieuw |
| OTA-upload krijgt geen antwoord | Klopt `OTA_HOST`? Staan laptop en controller op hetzelfde netwerk? Is de controller na het flashen opnieuw ingesteld met `OTA_PASSWORD`? |
| OTA-upload: "Authentication Failed" | `OTA_PASSWORD` in `.env` is anders dan op de controller: draai `provision_device.py` opnieuw (via USB) |
| Kaart Kompas: "Kalibratie verworpen" | Te weinig gedraaid of te dicht bij metaal; de vorige kalibratie blijft. Opnieuw, rondjes en achtjes, verder van metaal |
| Kompasnaald springt of valt weg bij kantelen | Assen van het kompas kloppen niet: meet ze met `tools/compass_axes.py` (zie de beheertaak hierboven) |
| Kompaslicht draait de verkeerde kant op | Zet `RING_CLOCKWISE` in `firmware/src/pins.h` om, flash via OTA en lijn de ring opnieuw uit |
| Ring loopt zwak rond in stand Doel van de opdracht | Geen GPS-fix (minder dan 4 satellieten): ga naar buiten, of test met `test_gps` |
| Geen rondje na een tocht buiten | Kijk met `watch_device.py <id>` of er `log_chunk`s en `log_chunk_ack`s langskomen. Zonder kloktijd (de communicator zag na het opstarten nog geen wifi) stuurt hij niets; een sessie met `boot_epoch` null telt niet mee. Een rondje van minder dan 2 buitenminuten wordt niet bewaard |
| Rondje blijft op **Stukken komen binnen** | Er ontbreekt een stuk (gat in `seq`) of de communicator is weer weg. Na 10 minuten zonder stuk sluit de backend het rondje met wat er is |
| #7: **Zonder weergegevens berekend** | Open-Meteo gaf geen antwoord (10 s); de buiten-score telt dan alleen satellieten en wifi. **Opnieuw berekenen** probeert het weer opnieuw (na 5 minuten) |
| Ring knippert elke 4 s kort oranje | Het log op flash is vol (`storage_full` bij het onderdeel `storage`, in de app **microSD**): laat de communicator thuis op wifi synchroniseren |
| De frontend krijgt geen antwoord van de API | Draait de backend op `BACKEND_PORT`? Staat `VITE_PROXY_TARGET` goed? Zie [configuratie.md](configuratie.md) |
