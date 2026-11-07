# Sprint 5b – fase 2: Kompas bouwen (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder
"Stand na fase 2".

- **Modus:** parallel (3 tracks)
- **Periode:** 2026-11-07
- **Resultaat:** klaar

## Agents

### Track A – Backend en simulator

- **Branch:** `sprint-5b/fase-2-a`
- **Gebouwd:** `publish_compass`/`publish_compasses`/`publish_all_compass`, de drie endpoints, testquestlogica in
  `services/compass.py`, publicatie bij plekwijzigingen, ontkoppelen, reset en nieuw apparaat; simulator en
  watch_device; `docs/beheer.md`.
- **Tests:** `test_test_quest.py` (nieuw), `test_contract_compass.py` (per rij van de foutcodetabel), `test_compass.py`,
  `test_simulator.py`, `test_watch_device.py`.
- **Controles:** pytest 871 groen op `21d2360`, ruff schoon, eigendom 13/0.
- **Commits:** `060250d`, `765979f`, `21d2360`.
- **Afwijkingen:** koppelen in `auth.py` niet gedaan (buiten eigendom); testquestlogica in `services/compass.py`.
- **Vastgelopen op:** niets.

### Track B – Frontend

- **Branch:** `sprint-5b/fase-2-b`
- **Gebouwd:** `DeviceCompassCard.vue`, plaatsing en telemetrie in `DeviceDetailView.vue`, conceptartikel.
- **Tests:** `DeviceCompassCard.spec.ts` (22), 3 extra in `DeviceDetailView.spec.ts`.
- **Controles:** lint, build groen; vitest 587 groen op `5096912`; eigendom 5/0.
- **Commits:** `bdf0d11`, `5096912`.
- **Afwijkingen:** API direct aangeroepen (geen servicefuncties in eigendom); in standen Uit/Noorden een uitleg in plaats
  van "Geen opdracht met een doel"; uitgeschakelde plekken staan in de keuzelijst.
- **Vastgelopen op:** niets. Niet visueel bekeken (geen backend). De reka-`Select` opent niet in jsdom; e2e dekt de klik.

### Track C – Firmware

- **Branch:** `sprint-5b/fase-2-c`
- **Gebouwd:** `lib/compass` (`compass_math`, `compass_ring`), `src/compass.{h,cpp}`, aanpassingen in `led_ring`,
  `head`, `sensors`, `commands`, `config_store`, `mqtt_link`, `pins.h`, `main.cpp`; versie 0.6.0.
- **Tests:** `test_compass` (21 nieuw), native 69/69.
- **Controles:** dev/prod/ota groen, flash 18,0 %, `test_contract.py` 47 groen, eigendom 21/0.
- **Commits:** `a5aac88`, `7be289c`, `241fcec`.
- **OTA:** 0.6.0 op firebeetle, online, heap ~228 KB, `heading_deg` stabiel; kalibratie terecht verworpen (bord lag
  stil). Retained `compass` lezen niet getest: de dev-backend draait op `main`.
- **Afwijkingen:** kalibratie wint van `unlinked` op de ring; ack `ok` = gestart; fix vanaf 4 satellieten.
- **Vastgelopen op:** de oriëntatie van de assen staat niet in tekst bij Adafruit; uit het bordbestand afgeleid.

## Leider

- **Mergen:** A → pytest 871/ruff groen; B → lint/build/vitest 587 groen; C → pio dev/prod/ota, native 69/69,
  `test_contract.py` 47 groen. Geen conflicten. Worktrees en branches opgeruimd.
- **Voorgelegd aan de gebruiker:** niets.
- **Todo's / open vragen:** geen nieuwe (live-stream-array volgt als todo in de integratie).

## Werkwijze

- **Ging goed:** drie tracks zonder één eigendomsovertreding of mergeconflict; elke track rapporteerde de testhash, die
  gelijk was aan de HEAD.
- **Ging minder:**
  - Het publicatiemoment "koppelen" zat in `auth.py`, dat in geen eigendomslijst stond. Pas track A ontdekte het gat.
  - Track B had geen eigendom over `services/`, dus de kaart roept de API direct aan; dat moet in de integratie
    rechtgezet worden.
  - Track C kon het lezen van een retained bericht niet op het bord testen: `watch_device.py` kon niet publiceren op
    `compass` en de dev-backend draait op `main`.
- **Verbetervoorstellen:**
  1. Zet in het bouwplan bij elk publicatie- of bijwerkmoment het bestand waar het gebeurt; dan valt een eigendomsgat al
     in fase 1 op.
  2. Neem servicefuncties (`services/*.ts`) voor nieuwe endpoints op in het fundament of in de eigendom van de
     frontendtrack.
  3. Laat `watch_device.py` in het fundament elk nieuw retained topic kunnen publiceren, zodat de firmwaretrack het op
     het bord kan testen zonder op de backend te wachten.
