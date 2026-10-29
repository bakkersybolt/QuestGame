# Sprint 3 – Luchtfoto en scan: bouwplan

Overdrachtsdocument voor de fases van sprint 3. De sprint wordt uitgevoerd door een leider-agent die de fases aan
subagents geeft (skill `sprint-plan`, mode 4). Start met: *"/sprint-plan uitvoeren sprint 3"*.

> **Voorlopig plan.** Dit bouwplan is gemaakt vóór sprint 2 is gebouwd, op verzoek van de gebruiker. Leg het bij de
> start naast "Stand na fase 3" in [`sprint-2-speelveld-kaart/bouwplan.md`](../sprint-2-speelveld-kaart/bouwplan.md)
> en het sprintverslag van sprint 2. Namen van bestanden, componenten en functies uit sprint 2 kunnen anders zijn
> geworden. Werk de secties "Huidige situatie" en de eigendomslijsten dan eerst bij (mode 1, stap 2).

Plakken uit [`overzicht.md`](../overzicht.md):
- 8. Eigen luchtfoto
- 9. AI-scan

Verslagen per fase en van de sprint staan in deze map.

## Doel van de sprint

Na deze sprint kan de beheerder een eigen luchtfoto uploaden en die met drie hoekpunten op de goede plek over de
kaart leggen. Dat is nodig als de PDOK-luchtfoto niet bruikbaar is (oud, wolken, bladerdek) of als hij een betere foto
heeft, zoals een eigen dronefoto. Een uitsnede van de PDOK-luchtfoto kan ook als foto worden bewaard.

Elke foto kan hij laten **scannen**: Claude herkent bomen, bomensingels, grasvelden, paden, schuren en ander erf, en
zet die als **voorstel** in de erf-editor. Daar past hij ze aan, accepteert hij ze of gooit hij ze weg.

**Klaar als**:
- Stroom A, stap 3, met de delen "(sprint 3)" uit `.docs/ontwerp/02-gebruikers-en-stromen.md` werkt in de app.
- Een upload ligt na het uitlijnen binnen ±2 m op de PDOK-foto.
- Een scan van de PDOK-uitsnede van Meenscharweg 39 stelt minstens de grote bomen, het grasveld en de bomensingels
  voor, op ongeveer de goede plek.

## Huidige situatie

Aan te vullen bij de start vanuit sprint 2. Verwacht:

- `yard_features` met `source` (`user`), `needs_check` en `YARD_PALETTE`/`YARD_GEOMETRY`.
- `YardEditor.vue`, `YardFeaturePanel.vue`, `PlayAreaMap.vue` en `lib/tiles.ts` (PDOK-laag).
- Alembic met de revisies `0001`/`0002`.
- `services/http.py`, `EXTERNAL_FIXTURES_DIR` en Playwright.
- Er is nog **geen Claude-koppeling** in de backend; die kwam oorspronkelijk in de verhaal-sprint. Deze sprint maakt
  de gedeelde client, die sprint 5 (verhaal) hergebruikt.
- Er is nog geen bestandsopslag. In productie overleeft alleen `/data` een deploy (`deploy/SERVER.md`).
- PDOK WMS `https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0`, laag `Actueel_orthoHR`, GetMap in EPSG:3857: getest
  op 25-10-2026 (200, image/jpeg).

## Gewenste situatie

- **Flow:** stroom A, stap 3 (sprint 3-delen): uploaden of PDOK-uitsnede bewaren → uitlijnen → scannen → voorstellen
  beoordelen.
- **Datamodel:** `aerial_photos` en `yard_features.aerial_photo_id` uit `04-datamodel.md`; `source = ai`.
- **API:** `05-api-en-toegang.md`, sectie "Luchtfoto's en AI-scan".
- **UI:** `06-schermen.md` #5, stap 2 met de luchtfotolaag en het scannen.
- **Regels:**
  - **Upload:**
    - jpg, png of webp (gecontroleerd met Pillow, niet op extensie), hooguit 15 MB;
    - EXIF (en dus GPS) wordt verwijderd;
    - verkleind tot hooguit 4096 px aan de langste zijde;
    - opgeslagen als `UPLOAD_DIR/aerial/<uuid>.jpg|png`.
  - **Uitlijnen:** drie hoekpunten (linksboven, rechtsboven, linksonder) bepalen een affiene omrekening
    pixel ↔ lon/lat (`georef.py`). Dat is genoeg voor draaien, schalen, verschuiven en scheeftrekken.
  - **PDOK-uitsnede:**
    - WMS GetMap voor de bbox van de veelhoek plus 10 m marge, in EPSG:3857;
    - ±0,1 m per pixel, hooguit 2048 px;
    - de hoekpunten volgen direct uit de bbox.
  - **Scan:**
    - Naar Claude gaat alleen het beeld, verkleind tot hooguit 1568 px aan de langste zijde. Geen adres, geen
      coördinaten, geen EXIF.
    - Claude geeft objecten in **pixelcoördinaten** van dat beeld. De backend rekent ze om naar lon/lat.
    - Ongeldige objecten vallen weg (geometrie past niet bij de soort, buiten het beeld).
    - Alleen objecten die (deels) binnen de veelhoek liggen, worden bewaard, als `yard_features` met
      `source = ai`, `needs_check = true` en `aerial_photo_id`.
    - Een nieuwe scan van dezelfde foto vervangt de voorstellen van die foto die nog `needs_check` hebben.
  - **Voorstellen:**
    - "Alles accepteren" zet `needs_check` uit;
    - "Voorstel weggooien" verwijdert de AI-onderdelen die nog `needs_check` hebben;
    - een geaccepteerd of aangepast onderdeel gedraagt zich als een eigen onderdeel.
  - **Privacy** (`08`): de hulptekst bij uploaden vraagt om een eigen foto of een foto die je mag gebruiken (geen
    Google-screenshots).

## Buiten scope

- Doelen (`places`) laten voorstellen door de scan. De scan levert alleen erf-onderdelen. Doelen komen uit het
  voorstel van sprint 2 of de beheerder zet ze zelf. *Te heroverwegen in het sprintverslag.*
- Meerdere foto's tegelijk zichtbaar mengen: er is één actieve fotolaag tegelijk.
- Automatisch uitlijnen (beeldherkenning tegen de PDOK-foto).

## Werkafspraken (gelden voor elke fase)

Gelijk aan [sprint 2](../sprint-2-speelveld-kaart/bouwplan.md#werkafspraken-gelden-voor-elke-fase), met deze
wijzigingen:

- **Git:** `sprint/3-luchtfoto-scan`; tracks op `sprint-3/fase-<n>-<track>`.
- **Gedeelde bestanden** (alleen in fundament of integratie), bovenop de lijst van sprint 2:
  `backend/app/services/claude_client.py`, `backend/app/services/playfield/georef.py`,
  `backend/requirements.txt`, `backend/tests/fixtures/aerial/**`.
- **Geen echte Claude-aanroepen in tests.** `get_claude_client` wordt in `conftest.py` vervangen door een
  `FakeClaude` die vaste antwoorden uit `tests/fixtures/aerial/` geeft. In e2e geeft `EXTERNAL_FIXTURES_DIR` ook het
  Claude-antwoord.
  - Eén echte proefscan per fase hooguit, alleen door de leider of track B, met de `ANTHROPIC_API_KEY` van de
    gebruiker in `backend/.env`.
  - Noem de kosten in het rapport.
- **Uploads in tests** gaan naar een `tmp_path` (`UPLOAD_DIR` overschreven in `conftest.py`), nooit naar
  `backend/data/`.
- Werk met de skill `claude-api` voor alles rond de Claude API (model-id's, vision, structured output).

## Besluiten (afgestemd met de gebruiker)

- **Eigen luchtfoto als terugvaloptie** (25-10-2026): kan de PDOK-luchtfoto niet worden opgehaald of is hij niet
  bruikbaar, dan uploadt de gebruiker zelf een foto en legt die op de juiste plek over de kaart.
- **De scan doet een voorstel** van de onderdelen; de gebruiker kan alles aanpassen.
- **De luchtfoto mag naar Claude**, zonder adres of coördinaten (ontwerp `08`).
- **De scan werkt op elke luchtfoto**, ook op een bewaarde PDOK-uitsnede. Zo is er één pijplijn (leider, volgt uit
  het ontwerp).
- **Twee sprints:** sprint 2 levert de kaart en de editor, sprint 3 de foto en de scan.

## Fase 1 – Fundament (sequentieel)

**Doel**: datamodel, opslag, Claude-client, omrekening en stubs vastleggen.

- **Migratie `0003_aerial_photos`:**
  - de tabel `aerial_photos`;
  - `yard_features.aerial_photo_id` (FK, `ondelete=SET NULL`);
  - `YardSource` + `ai`.
- **Dependencies:** `Pillow`, `anthropic` (laatste stabiele versie, vastgezet) in `requirements.txt`.
- **Config** (+ `docs/configuratie.md`):
  - `UPLOAD_DIR`: standaard `backend/data/uploads` lokaal; in productie `/data/uploads` via `deploy/app.env` of
    `APP_SECRETS`. Controleer bij de start hoe sprint 2 dit oploste; de deploybestanden niet zelf aanpassen, en meld
    het als er iets anders moet.
  - `MAX_UPLOAD_MB = 15`
  - `ANTHROPIC_API_KEY`
  - `SCAN_MODEL`: standaard volgens de skill `claude-api`, voorkeur een actueel Sonnet-model voor kosten en snelheid;
    te heroverwegen na de proefscan.
  - `SCAN_TIMEOUT_S = 90`
- **`services/claude_client.py`:** `get_claude_client()` (dependency, `AsyncAnthropic`) en `ClaudeError` (→ 502).
  Bedoeld om in sprint 5 (verhaal) te hergebruiken.
- **`services/playfield/georef.py`** (puur, met tests in `test_georef.py`):
  - `AffineGeoref.from_corners(corners, width, height)`;
  - `pixel_to_lonlat`, `lonlat_to_pixel`;
  - `bbox_corners_3857(bbox)`.

  Getest door heen en terug te rekenen met bekende hoekpunten (±0,01 m), ook voor gedraaide hoekpunten.
- **Schema's:**
  - `AerialPhotoRead` (met `image_url`);
  - `AerialPhotoUpdate` (`corners`, `opacity`);
  - `ScanResult` (`added`, `replaced`, `skipped_outside`, `skipped_invalid`);
  - `ScanSuggestion`: het structured-output-schema voor Claude, met `kind` (de `YardKind`s), `points_px`
    (`[[x,y],…]`), `radius_px` (alleen boom), `label` en `confidence` 0–1.
- **Stubs** (501), met de foutcodetabel:
  - `endpoints/aerial_photos.py` (track A);
  - `endpoints/yard_scan.py` voor `…/{id}/scan`, `accept-suggestions` en `suggestions` (track B).
- **Contracttests** per router.
- **Fixtures** `backend/tests/fixtures/aerial/`:
  - `meenscharweg_pdok.jpg`: een PDOK-WMS-uitsnede van ±80 × 80 m, CC BY 4.0, bronvermelding in `README.md`;
  - `meenscharweg_pdok.corners.json`;
  - `scan_response.json`: een realistisch Claude-antwoord voor die foto, met minstens één object buiten de veelhoek
    en één ongeldig object;
  - `tiny.png`, `not_an_image.txt`, `with_exif.jpg`.
- **`conftest.py`:** `FakeClaude`, en `UPLOAD_DIR` naar `tmp_path`.
- **Frontend:**
  - types genereren;
  - `services/playArea.ts`: dunne functies voor de nieuwe routes (upload als `multipart/form-data`, timeout 60 s;
    scan met timeout 120 s);
  - fixtures `aerialPhotoUnaligned`, `aerialPhotoAligned`, `aerialPhotoPdok`, `scanResult`, en
    `playAreaWithSuggestions` (AI-onderdelen met `needs_check`);
  - `PLAY_AREA_MESSAGES` aanvullen: `uploadPhoto`, `fetchPdokPhoto`, `alignPhoto`, `deletePhoto`, `scanPhoto`,
    `acceptSuggestions`, `discardSuggestions`.
- **E2E-hulp:** `EXTERNAL_FIXTURES_DIR` geeft ook de PDOK-WMS-uitsnede en het scanantwoord terug.

### Foutcodetabel

| Endpoint | Status | Wanneer | Tekst (frontend) |
| :--- | :--- | :--- | :--- |
| `POST /play-area/aerial-photos` | 409 / 413 / 415 | geen veelhoek / > 15 MB / geen jpg, png of webp | "Teken eerst je speelveld" / "De foto is te groot (hooguit 15 MB)" / "Dit bestand is geen foto" |
| `POST /play-area/aerial-photos/pdok` | 409 / 502 | geen veelhoek / WMS faalt of is te traag (30 s) | "Teken eerst je speelveld" / "De luchtfoto kon niet worden opgehaald, upload er zelf een" |
| `GET …/{id}/image`, `PATCH`, `DELETE …/{id}` | 404 | niet gevonden | "Niet gevonden" |
| `PATCH /play-area/aerial-photos/{id}` | 422 | geen drie hoekpunten, samenvallende of op één lijn liggende punten, `opacity` buiten 0–1 | "Controleer de invoer" |
| `POST …/{id}/scan` | 404 / 409 / 502 | niet gevonden / niet uitgelijnd / Claude faalt, is te traag of geeft geen geldig antwoord (na 1 nieuwe poging) | "Niet gevonden" / "Leg de luchtfoto eerst op de goede plek" / "De foto kon niet worden gescand, probeer het later opnieuw" |
| `POST /play-area/yard-features/accept-suggestions`, `DELETE /play-area/yard-features/suggestions` | 200 | ook als er niets is (`{"count": 0}`) | toast "N voorstellen geaccepteerd/weggegooid" |

## Fase 2 – Opslag, scan, uitlijnen en beoordelen (parallel)

**Doel**: vier tracks bouwen de fotoopslag (A), de scan (B), het uitlijnen (C) en het beoordelen van voorstellen (D).

### Track A – Luchtfoto-opslag (backend)

- Eigendom: `backend/app/services/aerial_photos.py`, `backend/app/api/v1/endpoints/aerial_photos.py`,
  `backend/tests/test_aerial_photos.py`, `backend/tests/test_contract_aerial_photos.py`,
  `docs/onderdelen/luchtfoto.md`
- Upload: valideren met Pillow (`Image.open` + `verify`), EXIF strippen, verkleinen, opslaan en de rij aanmaken.
- PDOK-uitsnede via WMS met `services/http.py`; de hoekpunten via `georef.bbox_corners_3857`.
- Het beeld serveren met `FileResponse` en het juiste content-type.
- Verwijderen: rij + bestand. De AI-onderdelen van die foto houden hun geometrie; `aerial_photo_id` wordt leeg.
- Tests:
  - elke rij uit de foutcodetabel;
  - EXIF is weg na de upload (`with_exif.jpg`);
  - het bestand staat onder `UPLOAD_DIR` en verdwijnt bij DELETE.

### Track B – AI-scan (backend)

- Eigendom: `backend/app/services/yard_scan.py`, `backend/app/services/yard_scan_prompt.md`,
  `backend/app/api/v1/endpoints/yard_scan.py`, `backend/tests/test_yard_scan.py`,
  `backend/tests/test_contract_yard_scan.py`, `docs/onderdelen/ai-scan.md`
- Skill `claude-api`: vision met een base64-beeld en structured output volgens `ScanSuggestion`. Bij een ongeldig
  antwoord volgt hooguit één nieuwe poging.
- **Prompt** (`yard_scan_prompt.md`, Engels):
  - Het beeld is een luchtfoto, noord boven, met de schaal in m/px.
  - Alleen de soorten uit het palet, met de juiste geometrie.
  - Pixelcoördinaten in het meegestuurde formaat.
  - Liever minder en zeker dan veel en onzeker.
  - Gebouwen van buren niet als `shed`.
- **Omrekenen en filteren:**
  - pixel → lon/lat via `georef`;
  - een boomstraal in px × m/px;
  - geometrie geldig maken of laten vallen (shapely);
  - binnen of deels binnen de veelhoek;
  - de voorstellen van dezelfde foto die nog `needs_check` hebben, vervangen.
- `accept-suggestions` en `suggestions` (weggooien).
- Tests met `FakeClaude` en `scan_response.json`:
  - aantallen in `ScanResult`;
  - een boom ligt op de verwachte plek (±1 m);
  - buiten de veelhoek of ongeldig valt weg;
  - een nieuwe scan vervangt alleen voorstellen met `needs_check`;
  - er gaan geen coördinaten of adres in het verzoek naar Claude: controleer de berichten die `FakeClaude` ontvangt.
- **Eén echte proefscan** op `meenscharweg_pdok.jpg`: resultaat (aantallen, een screenshot van de voorstellen op de
  kaart), tokens en kosten in het rapport. Maak bij tegenvallende plaatsbepaling een voorstel, bijvoorbeeld een raster
  over het beeld of het beeld in tegels scannen. Bouw zo'n voorstel niet zonder overleg met de leider.

### Track C – Luchtfoto uitlijnen (frontend)

- Eigendom: `frontend/src/components/play-area/AerialPhotoLayer.vue`, `AerialPhotoAlign.vue`,
  `AerialPhotoUpload.vue`, `AerialPhotoList.vue`, `frontend/src/composables/useAerialPhotos.ts`,
  `frontend/src/lib/georef.ts`, `frontend/src/content/help/speelveld/eigen-luchtfoto.md` (+ specs)
- Overlay met drie versleepbare hoekpunten. Bibliotheek: voorkeur `leaflet-imageoverlay-rotated` (precies drie
  hoekpunten); de leider zet de dependency in fase 1 in `package.json`. Anders een eigen `L.ImageOverlay` met een
  CSS-matrix.
- De eerste plaatsing van een upload: midden op de veelhoek, met de breedte van de veelhoek.
- Een transparantieschuif, en "Opslaan" (PATCH `corners`).
- `AerialPhotoUpload.vue`: slepen of kiezen, met de privacy-hulptekst.
- `AerialPhotoList.vue`: foto's, de actieve laag kiezen, verwijderen, "PDOK-uitsnede bewaren".
- `lib/georef.ts`: dezelfde affiene omrekening als de backend, voor het slepen van de hoeken. Specs met dezelfde
  testgevallen als `test_georef.py`.

### Track D – Scannen en voorstellen beoordelen (frontend)

- Eigendom: `frontend/src/components/play-area/YardEditor.vue`, `YardFeaturePanel.vue`, `ScanBar.vue`,
  `frontend/src/composables/useYardScan.ts`, `frontend/src/content/help/speelveld/erf-scannen.md` (+ specs)
- `ScanBar.vue`:
  - "Luchtfoto scannen" voor de actieve foto, met wachttoestand (tot 2 minuten) en uitleg wat er naar Claude gaat;
  - na de scan de toast "N onderdelen voorgesteld";
  - "Alles accepteren" en "Voorstel weggooien", met het aantal voorstellen.
- `YardEditor.vue`: AI-voorstellen gestippeld en met een badge "voorstel".
- `YardFeaturePanel.vue`: "Accepteren" per onderdeel (`needs_check` uit). Verschuiven of vervormen accepteert niet
  vanzelf.

## Fase 3 – Integratie (sequentieel)

**Doel**: de tracks samenvoegen, de fotolaag en de scanbalk in stap 2 koppelen, en de stroom end-to-end testen.

- Merge A en B (backend), daarna C en D (frontend), met controles na elke stap.
- `PlayAreaView.vue` en `PlayAreaMap.vue` (eigendom sprint 2-track C, nu integratie): fotolaag en lijst in stap 2,
  `ScanBar` boven de editor.
- **E2E** (`frontend/e2e/aerial-photo.spec.ts`):
  1. Speelveld uit de fixture.
  2. Upload `meenscharweg_pdok.jpg`.
  3. Drie hoeken naar de punten uit `corners.json` slepen en opslaan.
  4. Scannen (antwoord uit de fixture).
  5. Het aantal voorstellen klopt.
  6. Eén voorstel verslepen en accepteren.
  7. De rest weggooien.
  8. De kaartstap toont de geaccepteerde onderdelen.

  Ook een 415 bij een tekstbestand, volgens de foutcodetabel.
- In de echte browser met de PDOK-uitsnede de uitlijning controleren tegen de PDOK-tegels: een screenshot in het
  faseverslag.
- In de sprintverslag-evaluatie: is de kwaliteit van de scan goed genoeg, of is een vervolg nodig (tegels, ander
  model, doelen laten voorstellen)?
