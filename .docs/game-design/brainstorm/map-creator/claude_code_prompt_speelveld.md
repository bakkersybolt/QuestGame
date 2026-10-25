# Opdracht: speelveld-generator inbouwen in het basisstation

## Context

We bouwen een quest-game die spelers naar buiten stuurt, binnen een afgebakend speelveld rond hun huis. Buiten gebruikt de speler geen telefoon. Een ESP32-controller meet of de quest is gedaan en geeft met een lampje aan of de speler binnen het speelveld blijft. Een Python-basisstation op de MacBook maakt het speelveld en laat Claude het verhaal en de quests genereren.

Dit is POC-doel 1: **kunnen we met een paar stappen een game-map van de omgeving maken?** Buiten de codebase is dat al gelukt met een los prototypescript. Dat script moet nu een goed opgezet onderdeel van het basisstation worden.

Lees eerst `CLAUDE.md` en de map `docs/`, als die bestaan. Afspraken die daar staan gaan voor op deze prompt.

## Referentiemateriaal

Het prototype staat in `~/Development/maptest/`:

- `make_map.py`: het werkende prototype. Het gebruikt alleen de standaardbibliotheek en staat in één bestand. Dit is de **referentie voor het gedrag**, niet voor de structuur.
- `speelveld/osm_raw.json`: echte OpenStreetMap-data rond Meenscharweg 39, Vegelinsoord. Gebruik deze als testfixture.
- `speelveld/erf.geojson`: met de hand ingetekende objecten op het erf, zoals bomen, bomensingel, grasveld, oprit en questdoelen. Ook dit is een testfixture.
- `speelveld/playfield.json`, `map.svg` en `map.html`: de huidige uitvoer. Gebruik die om je resultaat mee te vergelijken.
- `make_map_v1.py`: een oudere versie zonder erf-ondersteuning. Die kun je negeren.

Kopieer de fixtures naar de testmap van de repository. Lees `make_map.py` volledig voordat je iets ontwerpt.

## Wat het prototype doet (en wat behouden moet blijven)

1. **Geocoding:** eerst de PDOK Locatieserver (`api.pdok.nl/bzk/locatieserver/search/v3_1/free`, `fq=type:adres`), omdat die tot op het gebouw nauwkeurig is voor Nederlandse adressen. Als reserve Nominatim, met een eigen User-Agent.
2. **OSM-data** ophalen via de Overpass API, met een reserve-mirror. Het zoekgebied is `radius * 1.4 + 10` meter. De query haalt ook het omliggende gebied op (`is_in` + `pivot`). De ruwe respons wordt gecachet als `osm_raw.json`, en met `--osm-file` kun je zonder netwerk draaien.
3. **Lokale projectie** naar meters ten opzichte van het adrespunt: x naar oost, y naar zuid (SVG-richting).
4. **Classificatie** van vlakken (water, bos, gras, akker, verharding, enzovoort), wegen, paden, waterlopen, hagen en hekken, gebouwen en bomen. Multipolygonen worden samengevoegd tot ringen.
5. **Basisgebouw:** het gebouw waar het adrespunt in ligt, anders het dichtstbijzijnde binnen 15 m.
6. **Eigen objecten uit `erf.geojson`.** Dit bestand wordt automatisch ingelezen als het in de uitvoermap staat, of je geeft het op met `--extra`. Het formaat is GeoJSON (lon/lat), en `properties.kind` bepaalt het soort object:
   - `Point`: `tree` (met kroonstraal `r` in meters) en `poi` (met `label` en `poi_type`);
   - `Polygon`: `tree_belt`, `lawn`, `paved`, `garden`, `water`, `playground`, `sand` en `shed`/`building`;
   - `LineString`: `path`, `hedge`, `fence`, `wall`, `ditch` en `stream`;
   - `check: true` betekent dat het object onzeker is en nog in het echt gecontroleerd moet worden.
   - Een gebouw waarin een eigen `poi` met `poi_type: "schuur"` ligt, telt als eigen bijgebouw en krijgt een eigen kleur.
7. **Selectie van questdoelen:** de eigen erf-doelen eerst (prioriteit 0), daarna de OSM-objecten op prioriteit en afstand. Doelen van hetzelfde type die binnen 3 m van elkaar liggen worden ontdubbeld, met maximaal 3 waterpunten en maximaal 20 doelen in totaal. Daarna worden ze op afstand gesorteerd en genummerd. Elk doel krijgt een afstand en een kompasrichting (N, NO, enzovoort) vanaf de basis.
8. **Uitvoer:**
   - `playfield.json`: middelpunt, straal, waarschuwingsstraal (standaard `max(r - 10, 0.75 * r)`), de grens als GeoJSON-polygoon en de questdoelen met lat/lon, afstand, richting en bron (`osm` of `erf`). Dit is het contract met de AI en straks met de controller.
   - `map.svg`: een getekende game-map in schetsstijl, met de basis, een oranje waarschuwingscirkel, een rode grenscirkel, het gebied buiten de grens verduisterd, genummerde doelen, een kompas en een schaalbalk.
   - `map.html`: de kaart met een legenda en een lijst met questdoelen.

## Harde regels

- **Privacy:** huizen van buren krijgen nooit een label of questdoel. Questdoelen liggen op het eigen erf of in de openbare ruimte.
- **Bronvermelding:** "© OpenStreetMap-bijdragers (ODbL)" staat altijd op de kaart en in `playfield.json`.
- **Geen data afleiden uit Google Maps of Google-satellietbeelden.** De huidige `erf.geojson` is voor deze test overgetrokken van een Google-screenshot. Dat mag voor de POC blijven staan als fixture, maar de echte oplossing mag er niet op leunen (zie fase 3).
- De grens- en afstandsberekening moet deterministisch en goed getest zijn, omdat de controller er straks op vertrouwt.

## Wat ik van je vraag

**Werk eerst een plan uit en leg het aan mij voor voordat je code schrijft.** Bekijk daarvoor de bestaande structuur van de codebase en pas je aan die structuur aan.

### Fase 1: refactor naar een module (kern)
- Splits het prototype in een package binnen het basisstation (bijvoorbeeld `home/playfield/`) met losse onderdelen voor geocoding, ophalen van OSM-data, projectie en geometrie, classificatie, erf-objecten, selectie van questdoelen, rendering en export.
- Maak duidelijke datamodellen (dataclasses of Pydantic) voor `Playfield`, `QuestTarget` en `ExtraFeature`, en een JSON-schema voor `playfield.json` en voor het `erf.geojson`-formaat.
- Bied een CLI met dezelfde opties als het prototype (`--radius`, `--warn`, `--out`, `--lat`/`--lon`, `--osm-file`, `--extra`).
- Code en commentaar in het Engels, gebruikersteksten op de kaart in het Nederlands.

### Fase 2: tests
- Gebruik pytest met de fixtures `osm_raw.json` en `erf.geojson`. Er mogen geen netwerkaanroepen in de tests zitten; mock geocoding en Overpass.
- Test minimaal:
  - het basisgebouw wordt gevonden;
  - de 10 questdoelen uit de huidige `playfield.json` komen terug, met dezelfde afstand (±0,5 m) en richting;
  - een punt in de tuin valt binnen de grens, een punt op 45 m valt in de waarschuwingszone en een punt op 60 m valt erbuiten;
  - een onbekend `kind` in `erf.geojson` geeft een duidelijke waarschuwing en geen crash;
  - buurhuizen hebben geen label.
- Controleer dat de SVG geldig is.

### Fase 3: voorstel, nog niet bouwen
Schrijf een kort voorstel (als beslissingsdocument in `docs/decisions/`, als die map bestaat) voor het intekenen van een erf zonder Google:
- de PDOK-luchtfoto (open data, ongeveer 8 cm per pixel, via WMS/WMTS) als achtergrond;
- een kleine lokale webpagina in het basisstation (bijvoorbeeld Leaflet) waarin de speler bomen, paden en doelen op die luchtfoto aanklikt, en die rechtstreeks `erf.geojson` opslaat;
- een compacte export voor de ESP32: middelpunt, straal en waarschuwingsstraal, plus eventueel de doelpunten.

### Documentatie
Werk `docs/` bij met wat er gebouwd is en waarom: het formaat van `playfield.json` en `erf.geojson`, en de privacyregel. Leg in een beslissingsdocument vast waarom we PDOK en OSM gebruiken en waarom we geen Google-data gebruiken.

## Klaar wanneer

- `python -m <package> "Meenscharweg 39, 8467 SC Vegelinsoord" --osm-file tests/fixtures/osm_raw.json --extra tests/fixtures/erf.geojson --lat 52.98491268 --lon 5.86354759` geeft een kaart die inhoudelijk gelijk is aan de huidige `map.html`;
- alle tests slagen zonder netwerk;
- de documentatie is bijgewerkt en het voorstel voor fase 3 ligt klaar.

## Bekende kanttekeningen in het prototype

- OSM-water krijgt het algemene label "Water". Gebruik de `name`-tag als die er is, of een beter type (vaart, sloot).
- De kaart gebruikt emoji als iconen en Google Fonts in de HTML. Dat is prima voor de POC, maar zorg dat de kaart ook offline leesbaar blijft.
- Er zijn nog geen tests of logging, en de foutafhandeling is minimaal.
