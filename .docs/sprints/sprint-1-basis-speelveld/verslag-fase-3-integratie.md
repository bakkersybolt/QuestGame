# Sprint 1 – fase 3: Integratie (verslag)

Wat er in deze fase gebeurde. De stand waar de volgende fase op voortbouwt staat in [`bouwplan.md`](bouwplan.md), onder
"Stand na fase 3".

- **Modus:** sequentieel (één fase-agent in de hoofdmap)
- **Periode:** 2026-10-24, ca. 41 minuten (agent)
- **Resultaat:** klaar

## Agents

### Fase-agent

- **Branch:** `sprint/1-basis-speelveld`
- **Gebouwd:**
  - De types opnieuw gegenereerd; er veranderde niets.
  - De fixtures vergeleken met echte antwoorden en aangepast.
  - De flowtest `test_flow_play_area.py`.
  - Een gedeelde fixture `mock_http`.
  - Inter verwijderd en een eigen geval voor de paletregel in `design-guard.spec.ts`.
  - De time-outs van Overpass en Nominatim verlengd.
  - Een sleutel voor dubbele adresresultaten.
  - De sectie `APP_PASSWORD` in `docs/beheer.md`.
- **Tests toegevoegd:**
  - backend: `test_flow_play_area.py` (1), en in `test_osm_places.py` een controle op de time-out (221 tests in totaal);
  - frontend: tests voor de time-outs, dubbele adressen, de Pydantic-422 onder het veld en de paletregel (200 tests in totaal).
- **Controles:** `pytest` 221, `ruff` groen, lint en build groen, `npm run test` drie keer 200/200. De laatste run draaide op `25e07ee`.
- **Commits:** `1c48b6d`, `8a95876`, `c767af2`, `7ad9036`, `1094fb5`, `73e8732`, `13e3a13`, `25e07ee`.
- **Fout gevonden in de browser:** Overpass deed 24 tot 37 s over een query. De backend wachtte 30 s en de frontend gaf na 10 s op (de standaard van axios), terwijl de backend de plekken daarna toch opsloeg. Opgelost in `8a95876`: 60 s in de backend, 75 en 20 s in de frontend.
- **Afwijkingen:**
  - De time-outs zijn langer dan in het bouwplan.
  - `mock_http` geldt voor alle tests, niet alleen voor die van track A.
  - Er gingen meer echte verzoeken naar buiten dan gevraagd: Nominatim 3 en Overpass 6 (bij het zoeken naar de oorzaak van de time-out).
- **Vastgelopen op:**
  - Een `&&`-keten met `| tail` verborg dat de tests faalden. Daardoor kwam er een rode commit, die met `--amend` is hersteld.
  - zsh splitst `$VAR` niet in losse woorden.
  - De eerste `createdb` duurde meer dan 120 s.
  - Het browserscript vroeg bij elke run opnieuw iets aan de externe diensten.

## Leider

- **Mergen:** niet nodig.
- **Controles na de fase:** zelf opnieuw gedraaid. `pytest` 221, `ruff` groen, lint en build groen, `npm run test` drie keer 200/200. De poorten 8210 en 5310 zijn vrij.
- **Screenshots bekeken:** #5 op 1280 px in het donkere thema en op 390 px in het lichte thema. De kaart en de lijst zijn leesbaar en de markers en de grens hebben de themakleur.
- **Voorgelegd aan de gebruiker:** niets.
- **Todo's:** nieuw `.todos/backend/app/services/overpass-traag-uitwijken-of-melden.md`, `.todos/frontend/src/components/play-area/adresresultaten-dubbel-en-lang.md` en `.todos/frontend/src/components/play-area/plekken-met-dezelfde-naam.md`.

## Werkwijze

- **Ging goed:**
  - De echte browserrun vond een fout die geen unittest kon vinden: de time-outketen bij Overpass.
  - De vergelijking van de fixtures met echte antwoorden vond dubbele resultaten van Nominatim.
  - De agent ruimde al zijn processen op, zoals gevraagd.
- **Ging minder:**
  - Een pipe zonder `pipefail` liet een falende testrun groen lijken.
  - Er gingen meer verzoeken naar de echte diensten dan nodig, omdat er geen mocks voor de browser waren.
- **Verbetervoorstellen:**
  1. Neem `set -o pipefail` op in de werkafspraken, of verbied `| tail` op testcommando's waarvan de uitkomst telt.
  2. Zet e2e met Playwright op, met `page.route`-mocks voor Overpass en Nominatim (todo `.todos/frontend/e2e-tests-met-playwright.md`). Dan wordt de browserrun herhaalbaar en hoeven er geen echte verzoeken meer naar buiten.
