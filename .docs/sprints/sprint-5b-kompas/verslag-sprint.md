# Sprint 5b – Kompas op de led-ring (sprintverslag)

Plan: [`bouwplan.md`](bouwplan.md). Faseverslagen: [fase 1](verslag-fase-1-fundament.md),
[fase 2](verslag-fase-2-tracks.md), [fase 3](verslag-fase-3-integratie.md),
[fase 3b](verslag-fase-3b-ring-uitlijnen.md), [fase 3c](verslag-fase-3c-assen-en-stabiliteit.md).

## Samenvatting

De led-ring van de communicator werkt als kompasnaald. De beheerder kiest op #9 de stand (uit, noorden, doel van de
opdracht), kalibreert het kompas, lijnt de ring uit en geeft een testopdracht "Ga naar …". Op de FireBeetle (firmware
0.6.2) wijst de ring rechtop netjes het noorden aan; de doelstand is met de simulator end-to-end getest.

## Opgeleverd

- [x] **30. Kompas wijst het noorden:** stand "Noorden", kalibreren, ring uitlijnen (nieuw, ook bij een verticaal
  kompasbordje), kantelcorrectie met gyrofilter. Op hardware bevestigd: rechtop wijst de ring het noorden. Kantelen en
  de assenmeting nog niet op hardware getest (todo).
- [x] **31. Kompas wijst naar het doel:** testopdracht `go_to_place`, retained topic `compass` met doel, afstand en
  peiling in de app, ook zonder wifi (NVS). Getest met de simulator in e2e; buiten op de FireBeetle nog niet (todo
  `.todos/firmware/src/kompas-hardwaretest-afronden.md`).

## Uitproberen

1. `appcreator dev`, log in als beheerder, ga naar #9 Apparaten → het apparaat → tab Overzicht → kaart **Kompas**.
2. "Kompas kalibreren": 20 s rondjes en achtjes. Bij "Kompas:" staat daarna "gekalibreerd …".
3. "Ring uitlijnen": de witte led naar het noorden draaien (kompas van de telefoon), "Vastleggen".
4. Stand "Noorden": draai de communicator rechtop; het ijsblauwe licht blijft op het noorden.
5. Stand "Doel van de opdracht", "Testopdracht geven" naar een plek: de kaart toont "Wijst naar: …" en de afstand.
   "Testopdracht stoppen" zet de ring terug op de kop.
6. Zonder hardware: `backend/.venv/bin/python tools/simulate_device.py` speelt het kompas na (afstand loopt af).

## Controles

| Controle | Resultaat |
| :--- | :--- |
| Backend `pytest` | 915 geslaagd |
| Backend `ruff check .` (en `tools/`) | schoon |
| Frontend `npm run lint` + `vue-tsc --build --force` | schoon |
| Frontend `npm run build` | geslaagd |
| Frontend `npm run test` | 598 geslaagd, 3× achter elkaar |
| End-to-end | 26/26, waaronder `compass.spec.ts` (stand, testopdracht, afstand, stoppen, kalibreren, uitlijnen, fouten) |
| Firmware | `pio run -e dev/prod/ota` geslaagd (flash 18,1 %), native 92/92 |
| Hardware | 0.6.2 via OTA op firebeetle; noorden bevestigd door de gebruiker |

## Documentatie

| Document | Wijziging | Waarom |
| :--- | :--- | :--- |
| `docs/onderdelen/kompas.md` | gewijzigd (van stub naar volledig) | nieuw onderdeel |
| `docs/onderdelen/firmware.md`, `koppeling.md`, `onboarding.md` | gewijzigd | module `compass`, topic, commando's, koppelen |
| `docs/beheer.md`, `configuratie.md`, `testen.md`, `architectuur.md` | gewijzigd | beheertaken, problemen, constanten, tests |
| `tools/README.md` | gewijzigd | `watch_device.py compass`, `compass_axes.py` |
| `frontend/src/content/help/apparaten/kompas.md` | toegevoegd (gepubliceerd) | kaart Kompas |
| `frontend/src/content/help/apparaten/apparaat.md`, `beheer/instellingen.md` | gewijzigd | verwijzing, testopdracht |

## Afwijkingen van het ontwerp

- **Ring uitlijnen** (`align_ring`) in plaats van vaste constanten `RING_LED0_DEG`: het kompasbordje zit verticaal.
- **Gyroscoop** in de koersberekening en een instelbare assenomzetting `MAG_AXES`; diagnose in de live-stream.
- Voorrang op de ring: tests > kalibratie > uitlijnen > `unlinked` > kompas > kop.
- Bijgewerkt: `03-hardware-en-koppeling.md`, `04-datamodel.md`, `05-api-en-toegang.md`, `06-schermen.md`,
  `08-randvoorwaarden-en-scope.md`.

## Open vragen en todo's

- Open vragen: `.docs/open-vragen/kompas-op-communicator.md` aangevuld (spelgebruik blijft bij de game-designer).
- Todo's: nieuw `.todos/firmware/src/kompas-hardwaretest-afronden.md`; opgelost `live-stream-array-vergroten.md`;
  bijgewerkt `.todos/frontend/e2e/specs-onafhankelijk-maken.md`.
- Klein verschil: de firmware logt `Kompas: north`, de simulator `kompas: noorden`.

## Commits op main

- Merge-commit van `sprint/5b-kompas` (na afsluiten). Belangrijkste: `0ae1a71` contract, `fb02d62` migratie 0007,
  `bf3a5ca`/`5460f5d`/`205faf8` merges tracks A/B/C, `1d4ad0e` koppelen, `e0287ba` e2e, `1e41460` uitlijnen (0.6.1),
  `3319efb` gyro en diagnose (0.6.2), `919b670` `compass_axes.py`, `54f174d`/`93e138d` docs.

## Cijfers

| | |
| :--- | :--- |
| Fases | 5 (fundament, tracks, integratie, 3b, 3c): 4 sequentieel, 1 parallel |
| Agents gestart | 8 (1 + 3 + 1 + 1 + 1 + documentatie) |
| Parallelle tracks | 3 |
| Mergeconflicten | 0 |
| Herstelrondes na falende controles | 0 |
| Handmatige ingrepen (leider / gebruiker) | 2 / 3: leider twee live-metingen; gebruiker montage-info, twee meetrondes, hardwaretest |

## Evaluatie werkwijze

**Ging goed**

- Drie parallelle tracks zonder eigendomsovertreding of mergeconflict; elke testhash klopte met de HEAD.
- OTA plus `watch_device.py` liet agents de firmware zelf op het echte bord controleren.
- Meten met de live-stream gaf snel een harde diagnose (stil goed, kantelen fout) in plaats van gissen.

**Ging minder**

- De montage van het kompasbordje (verticaal) stond niet in het ontwerp; fase 2 ging uit van een plat bordje en van
  gelijke assen. Dat kostte twee extra fases (3b, 3c). De native tests met een zelfbedacht sensormodel konden dat niet
  vangen.
- Eigendomsgaten: koppelen (`auth.py`) en frontendservices stonden in geen lijst.
- Twee rijen in de foutcodetabel zeiden "backend-`detail`", wat `useApiError` nooit toont.
- `vue-tsc --build` (incrementeel) miste een typefout.
- Een meetinstructie met tijdvakken was voor de gebruiker niet uit te voeren.

**Verbetervoorstellen**

1. **Bouwplan-template en mode 1 scherper:** foutcodetabel alleen in termen van `messages`/generieke tekst; per
   publicatie- of bijwerkmoment het bestand; servicefuncties (`services/*.ts`) in fundament of frontendtrack; bij
   sensoren die van de ligging afhangen vragen hoe ze zijn ingebouwd (`.docs/hardware/`); woordgrens hulpartikelen
   (250) in de werkafspraken; contractwerk "met de hand". *Waarom:* fase 1-, 2- en 3b-incidenten. *Effect:* gaten vallen — **Status:** doorgevoerd (`7358c8f`)
   in fase 1 op.
2. **Hardware testbaar vanaf het fundament:** `watch_device.py` kan elk nieuw retained topic publiceren; nieuwe sensoren
   krijgen ruwe diagnosewaarden in de live-stream; een echte opname (`--save`) wordt fixture voor een replaytest;
   meetinstructies voor de gebruiker als één handeling of stopwatchtabel. *Waarom:* track C kon niet testen, de
   asfout werd pas bij de gebruiker zichtbaar. *Effect:* hardwarefouten vóór de hardwarestop. — **Status:** doorgevoerd (`7358c8f`)
3. **Typecheck zonder cache:** `vue-tsc --build --force` in `npm run lint`. *Waarom:* fase 1. *Effect:* geen gemiste — **Status:** doorgevoerd (`7358c8f`)
   typefouten.
4. **`tools/api_snapshot.py`:** antwoorden van nieuwe endpoints dumpen tegen een testbackend voor de fixturecontrole.
   *Waarom:* fase 3 deed het met een los script. *Effect:* herhaalbare integratie. — **Status:** doorgevoerd (`daf5f6a`, `aa70be9`, verwijzing in de skill `sprint-plan`)
