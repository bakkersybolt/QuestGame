# API en toegang

- **Inloggen:** geen accounts, wel één wachtwoord. Het wachtwoord staat in de omgevingsvariabele `APP_PASSWORD` (in productie via het GitHub-secret `APP_SECRETS`). `POST /auth/login` controleert het en zet een `httpOnly`-cookie dat 30 dagen geldig is. Er is geen gebruikerstabel en geen registratie.
  - **Cookie (besluit sprint 1):** naam `questgame_session`, waarde `<verloopmoment-unix>.<hmac-sha256-hex>`. De sleutel is `sha256("questgame-session:" + APP_PASSWORD)`, dus er is geen extra geheim nodig en een ander wachtwoord logt iedereen uit. Vlaggen: `httpOnly`, `SameSite=Lax`, `path=/`, `Max-Age` 30 dagen, `Secure` als `DEBUG` uit staat. Wachtwoord en handtekening worden vergeleken met `hmac.compare_digest`.
  - **Rem:** hooguit 10 mislukte pogingen per minuut, voor alle clients samen (in het geheugen). Daarna geeft elke poging 429, ook die met het goede wachtwoord, tot de oudste fout een minuut oud is. Een rem per IP werkt niet goed achter Traefik, en er is maar één gebruiker.
- **Waarom:** de app draait live op <https://aaronbakker.nl>. Zonder beveiliging kan iedereen hoofdstukken laten genereren (kosten van de Claude API), het speelveld zien (in feite het huisadres) en de controller bedienen.
- **Rechten:** beheerder en speler gebruiken hetzelfde wachtwoord en mogen alles. Alle endpoints onder `/api/v1` vragen het cookie, behalve `/health` en `/auth/*`; zonder geldig cookie volgt 401 "Log opnieuw in". Dat geldt ook voor de WebSocket `/devices/stream`: die accepteert de verbinding eerst en sluit dan met code `4401`, want een weigering vóór het accepteren komt in de browser aan als 1006. De frontend verbindt daarna niet opnieuw en gaat naar het inlogscherm.
- **Lokaal:** is `APP_PASSWORD` leeg en staat `DEBUG` aan, dan staat de beveiliging uit. Is `APP_PASSWORD` leeg terwijl `DEBUG` uit staat, dan start de backend niet.
- **Controller:** gebruikt MQTT met een eigen broker-account en merkt niets van het wachtwoord.

Alle paden staan onder `/api/v1`. "Wie mag" is overal: ingelogd (met het wachtwoord).

## Toegang

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| POST | /auth/login | Wachtwoord controleren en het cookie zetten |
| POST | /auth/logout | Het cookie wissen |
| GET | /auth/me | Ingelogd of niet, en of het wachtwoord aan staat (voor de frontend); nooit 401 |

## Speelveld (stroom A)

Er is één speelveld, dus de paden hebben geen id. De backend maakt het bij het opstarten aan als het nog ontbreekt.

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /play-area | Het speelveld met alle plekken |
| PUT | /play-area | Naam en grens opslaan; het middelpunt wordt het zwaartepunt en plekken buiten de nieuwe grens gaan uit |
| GET | /play-area/geocode?q= | Adres zoeken via Nominatim (3–200 tekens, hooguit 5 resultaten). Slaat niets op en verplaatst alleen de kaart. Via de backend, zodat hij een eigen `User-Agent` zet, 1 verzoek per seconde aanhoudt en het achter het wachtwoord staat (aanvulling sprint 1) |
| POST | /play-area/places/fetch-osm | Plekken binnen de grens ophalen uit OpenStreetMap (Overpass API) en toevoegen zonder dubbelingen (`osm_id`), hooguit 100 nieuwe per keer |
| POST | /play-area/places | Een eigen plek toevoegen (`source` = `custom`), alleen binnen de grens |
| PATCH | /play-area/places/{id} | Een plek aan- of uitzetten, of de naam wijzigen; aanzetten alleen binnen de grens |
| DELETE | /play-area/places/{id} | Een eigen plek verwijderen; OSM-plekken alleen uitzetten |

## Speler en verhaal (stroom B)

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /player | De ene speler (de backend maakt hem aan als hij ontbreekt) |
| PUT | /player | Naam en leeftijd wijzigen |
| GET | /chapters | Alle hoofdstukken, met de quest en de status |
| GET | /chapters/{id} | Eén hoofdstuk met de quest en de pogingen (rondjes) |
| POST | /chapters | Nieuw hoofdstuk en quest laten schrijven door Claude; de quest wordt gecontroleerd tegen de catalogus, met hooguit twee nieuwe pogingen |
| POST | /quests/{id}/send | `start_quest` naar de controller sturen; mag opnieuw na `failed` |
| GET | /quest-types | De questcatalogus met de schema's, voor weergave |

## Rondjes en resultaat (stroom C)

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /outings | De rondjes, nieuwste eerst, met het resultaat; pagineren met `limit` (max 100) en `offset` |
| GET | /outings/{id} | Eén rondje met het resultaat en een tijdlijn (activiteit en buiten-score per minuut) |
| POST | /outings/{id}/evaluate | Opnieuw berekenen, bijv. na het aanpassen van de formule |

De logstukken zelf komen binnen via MQTT, niet via de REST-API.

## Kalibratie

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| POST | /devices/{device_id}/recordings | `record_raw` starten met `label` (`run`/`walk`/`still`) en `seconds` (10–60) |
| GET | /devices/{device_id}/recordings | De opnames; met `?format=csv` als CSV om drempels af te stellen |

## Wat er al is

De bestaande endpoints onder `/devices` (lijst, aanmaken, verwijderen, wachtwoord vernieuwen, metingen, commando's) blijven, nu achter het wachtwoord. Live updates lopen via de bestaande WebSocket `/devices/stream`, uitgebreid met berichten van het type `outing` (stuk binnen, rondje berekend) en `quest` (bevestigd door de controller).

## Bewust weggelaten

Speelvelden of spelers aanmaken en verwijderen: er is er telkens één.

## Foutcodes

| Status | Wanneer | Tekst voor de gebruiker |
| :--- | :--- | :--- |
| 401 | Geen of verlopen cookie, of een fout wachtwoord | "Wachtwoord onjuist" / "Log opnieuw in" |
| 404 | Hoofdstuk, quest, plek of rondje bestaat niet | "Niet gevonden" |
| 409 | Plekken ophalen of een eigen plek toevoegen zonder grens | "Teken eerst je speelveld" |
| 409 | Een plek uit OpenStreetMap verwijderen | "Een plek uit OpenStreetMap kun je alleen uitzetten" |
| 409 | Nieuw hoofdstuk terwijl er nog een quest `open` of `sent` staat | "Maak eerst de huidige quest af" |
| 409 | Quest versturen die al `completed` is | "Deze quest is al gehaald" |
| 422 | Ongeldige grens (geen geldige veelhoek, zelfsnijdend of groter dan 25 km²) of parameters buiten de grenzen | "Controleer de invoer" (bij de grens met de reden erachter) |
| 422 | Een plek toevoegen of aanzetten buiten de grens | "Deze plek ligt buiten het speelveld" |
| 429 | De inlogrem is bereikt | "Te veel pogingen, wacht een minuut" |
| 502 | Claude geeft na de nieuwe pogingen geen bruikbaar antwoord | "Het verhaal kon niet worden gemaakt, probeer het later opnieuw" |
| 502 | Overpass faalt of is te traag (60 s) | "De plekken konden niet worden opgehaald, probeer het later opnieuw" |
| 502 | Nominatim faalt of is te traag (10 s) | "Het adres kon niet worden gezocht, probeer het later opnieuw" |
| 503 | De controller is offline bij versturen | "De controller is niet verbonden" |
