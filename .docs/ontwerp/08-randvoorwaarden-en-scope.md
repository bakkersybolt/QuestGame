# Randvoorwaarden en scope

## Koppelingen

| Dienst | Waarvoor | Kosten en sleutel |
| :--- | :--- | :--- |
| Claude API | Hoofdstuk en quest schrijven, met structured output (een JSON-schema uit de questcatalogus) | Betaald. `ANTHROPIC_API_KEY` in `APP_SECRETS`. Er is in de PoC geen dagelijks maximum op het aantal hoofdstukken; de kosten blijven in toom door het wachtwoord |
| OpenStreetMap-tegels | De kaart in #5 | Gratis, met bronvermelding op de kaart |
| Overpass API | Plekken binnen de grens van het speelveld ophalen | Gratis; alleen op verzoek van de beheerder, niet automatisch |
| Nominatim | Een adres zoeken om de kaart te centreren | Gratis, maximaal 1 verzoek per seconde, met een eigen `User-Agent` |
| Open-Meteo | Het echte weer tijdens een rondje (temperatuur, vocht, zon op of onder) voor de buiten-score | Gratis, geen sleutel |

## Omvang

Eén speler, één controller, een paar rondjes per week van hooguit 2 uur. Dat zijn een paar honderd KB log per rondje. De database blijft klein; prestaties zijn geen punt.

## Gegevens

- **Wat er wordt opgeslagen:** de voornaam en leeftijd van een kind, en het speelveld rond het huis (in feite het adres).
- **Naar Claude** gaan alleen de naam, de leeftijd, het soort plek en de naam van de plek ("speeltuin", "de grote eik"). Er gaan geen coördinaten naar Claude.
- **Naar Open-Meteo** gaat alleen het middelpunt van het speelveld, afgerond op twee decimalen (± 1 km).
- **GPS:** de controller logt in de PoC geen posities, alleen het aantal satellieten. Er ligt dus geen looproute van het kind op de server.
- Alles staat achter het wachtwoord (zie `05-api-en-toegang.md`). De back-ups staan op de eigen server.

## Hosting

Productie op de hobbyserver (<https://aaronbakker.nl>), uitgerold via GitHub Actions bij een push naar `main` (skill `hobbyserver-deploy`). De controller verbindt in productie via `wss://aaronbakker.nl/mqtt`.

## Buiten scope voor de eerste versie

1. **Het slot op het spel.** In de PoC kan de speler altijd verder als de quest is gehaald; het afsluiten van de game zelf komt later.
2. **GPS-grensbewaking** met een waarschuwingszone en het rode lampje, en quests als "ren van A naar B" (en `stand_still` op een bepaalde plek).
3. **De camera en fotoquests.**
4. **Het verhaalgeheugen:** Claude verwerkt eerdere resultaten nog niet in het vervolg.
5. **Meerdere spelers**, accounts en rollen.
6. **BLE-instellen**, een wifi-instelpagina en **OTA-updates**.
7. **De exacte hardwarekeuze en een behuizing** (todo `.todos/firmware/hardware-onderdelen-kiezen.md`) en **de knop** (open vraag `.docs/open-vragen/knop-op-controller.md`).
8. **Voorlezen** van het verhaal (text-to-speech).
9. **Een dagelijks maximum** op het aantal hoofdstukken.
