# Randvoorwaarden en scope

## Koppelingen

| Dienst | Waarvoor | Kosten en sleutel |
| :--- | :--- | :--- |
| Claude API | Hoofdstuk en quest schrijven, met structured output (een JSON-schema uit de questcatalogus); vanaf sprint 3 ook een luchtfoto scannen op erf-onderdelen | Betaald. `ANTHROPIC_API_KEY` in `APP_SECRETS`. Er is in de PoC geen dagelijks maximum op het aantal hoofdstukken; de kosten blijven in toom door het wachtwoord |
| OpenStreetMap-tegels | De kaart in #5 | Gratis, met bronvermelding op de kaart |
| Overpass API | De OSM-laag en voorgestelde doelen rond de basis ophalen | Gratis; alleen op verzoek van de beheerder, niet automatisch; met een reserveserver |
| PDOK Locatieserver | Een adres zoeken (nauwkeurig tot op het gebouw) | Gratis open data, geen sleutel |
| Nominatim | Reserve voor het zoeken van een adres | Gratis, maximaal 1 verzoek per seconde, met een eigen `User-Agent` |
| PDOK-luchtfoto (WMTS/WMS) | Ondergrond om het erf in te tekenen; uitsnede voor de AI-scan (sprint 3) | Gratis open data (CC BY 4.0), geen sleutel; bronvermelding "Luchtfoto: Beeldmateriaal.nl / PDOK" |
| Open-Meteo | Het echte weer tijdens een rondje (temperatuur, vocht, zon op of onder) voor de buiten-score | Gratis, geen sleutel |

## Omvang

Eén speler, één communicator die continu logt zolang hij aanstaat (herzien 2026-11-07). Dat is ± 100–200 KB log per uur aan; met een paar uur per dag is dat enkele honderden MB per jaar. Sinds het besluit over #12 Metingen (2026-11-14) is er geen tijdgrens meer: het log en de metingen blijven bewaard, zodat alle rondjes met nieuwe instellingen opnieuw te berekenen zijn. Voor lange periodes zijn er minuutwaarden (`sensor_minutes`). De database blijft klein genoeg voor de hobbyserver.

## Gegevens

- **Wat er wordt opgeslagen:** de voornaam en leeftijd van een kind, en het speelveld rond het huis (in feite het adres).
- **Naar Claude** gaan alleen de naam, de leeftijd, en per questdoel het soort, de naam, de afstand en de richting vanaf de basis ("de grote eik, 26 m noord"). Er gaan geen coördinaten of adres naar Claude.
- **AI-scan (sprint 3):** een luchtfoto van het erf mag naar Claude, zonder adres, coördinaten of EXIF. Wat Claude terugstuurt is een voorstel; de beheerder controleert het.
- **Google-beelden:** de app neemt geen gegevens over uit Google Maps of Google-satellietbeelden (voorwaarden van Google). De ondergrond is de PDOK-luchtfoto of een eigen foto; de hulptekst bij uploaden vraagt om een eigen foto of een foto die je mag gebruiken.
- **Buren:** huizen van buren krijgen nooit een label of questdoel. Doelen liggen op het eigen erf of in de openbare ruimte, en altijd binnen de veelhoek.
- **Uploads** staan alleen onder `/data` (`UPLOAD_DIR`), zodat ze een deploy overleven en in de back-up zitten.
- **Naar Open-Meteo** gaat alleen het middelpunt van het speelveld, afgerond op twee decimalen (± 1 km).
- **GPS:** de controller logt in de PoC geen posities, alleen het aantal satellieten. Er ligt dus geen looproute van het kind op de server.
  - **Kompas (sprint 5b):** de communicator leest zijn positie alleen in het geheugen om peiling en afstand naar het doel te berekenen. De positie wordt nooit verstuurd, gelogd (ook niet met `LOG_DEBUG`) of bewaard (niet in NVS of flash) en verloopt na 15 s.
  - **Afstand en peiling naar het doel gaan wel naar de app** (`target_distance_m`, `target_bearing_deg`, alleen in de stand `target` met een GPS-fix, in de telemetrie). Bewuste keuze van de gebruiker (2026-11-07): handig bij het testen, en geaccepteerd dat dat ongeveer verraadt waar het kind is ten opzichte van een bekende plek.
  - Naar de communicator gaan de coördinaten van de doelplek (retained op `compass`); dat is een plek van het speelveld, geen positie van het kind.
- Beheer staat achter het wachtwoord; de speler komt met de code van 4 cijfers alleen bij het controlescherm en de kaart, zonder adres of coördinaten (zie `05-api-en-toegang.md`). De code zelf staat leesbaar in de database. De back-ups staan op de eigen server.

## Hosting

Productie op de hobbyserver (<https://aaronbakker.nl>), uitgerold via GitHub Actions bij een push naar `main` (skill `hobbyserver-deploy`). De controller verbindt in productie via `wss://aaronbakker.nl/mqtt`.

## Buiten scope voor de eerste versie

1. **Het slot op het spel.** In de PoC kan de speler altijd verder als de quest is gehaald; het afsluiten van de game zelf komt later.
2. **GPS-grensbewaking** met een waarschuwingszone en het rode lampje (de cirkel met straal en marge ligt sinds speelveld 2.0 wel klaar in de backend en in `playfield.json`), en quests als "ren van A naar B" (en `stand_still` op een bepaalde plek). Sprint 5b bouwde wel het kompas naar een plek (`go_to_place`); beoordelen of het kind er was volgt in sprint 6.
3. **De camera en fotoquests.**
4. **Het verhaalgeheugen:** Claude verwerkt eerdere resultaten nog niet in het vervolg.
5. **Meerdere spelers**, accounts en rollen.
6. **BLE-instellen** en een wifi-instelpagina. **OTA-updates** vallen sinds sprint 4 wel binnen de scope: via wifi met PlatformIO, met rollback (zie `03-hardware-en-koppeling.md`, Updates). Bijwerken via de backend of de app valt erbuiten (open vraag `.docs/open-vragen/ota-via-backend.md`).
7. **Een behuizing** en **de knop** (open vraag `.docs/open-vragen/knop-op-controller.md`). De onderdelen zelf zijn gekozen: `.docs/hardware/design-docs/componenten.md`.
8. **Voorlezen** van het verhaal (text-to-speech).
9. **Een dagelijks maximum** op het aantal hoofdstukken.
