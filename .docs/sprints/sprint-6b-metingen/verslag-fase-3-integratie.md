# Verslag fase 3 – Integratie

## Agent
- **Branch:** `sprint/6b-metingen`.
- **Commits:** 0122607, abc3011, 29de1f5, 0e9299c, dfd2a2f.
- **Gebouwd:**
  - `log_received_at` met de lijn "log binnen";
  - live verversen op `log_chunk`;
  - snapshots: twee afwijkingen in de fixture gecorrigeerd;
  - de e2e-spec voor #12 (3 scenario's, groen);
  - de knop "Metingen in nieuw venster" (extra wens van de gebruiker);
  - het gepubliceerde hulpartikel.
- **Controles:**
  - pytest 1405, ruff groen;
  - lint, build en vitest 727 groen;
  - laatste volledige run op dfd2a2f.
- **E2E volledig:** rood door twee bestaande tests die wachten op de kop "Communicator gevonden". Die kop is weg sinds 4b3acac, dat al op `main` stond. Vastgelegd als open vraag.

## Werkwijze
- **Goed:**
  - De snapshotvergelijking vond twee afwijkingen in de fixtures.
  - De extra wens kon via een bericht aan de lopende agent mee, zonder een nieuwe fase.
- **Minder goed:**
  - Een e2e-fout die al op `main` stond, kwam pas in deze sprint aan het licht.
  - Een volledige e2e-run kostte 37 minuten, omdat Chrome niet wilde opstarten.
  - De spec liep eerst in de verkeerde volgorde mee met gedeelde e2e-data.
- **Voorstel:** een snelle e2e-run (project `chrome`, ongeveer 1 minuut) bij elke merge naar `main`, of in CI.
