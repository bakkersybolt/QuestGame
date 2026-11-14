# API en toegang

- **Twee ingangen (besluit 2026-11-07):** de beheerder logt in met het wachtwoord (hieronder), de speler met de code van 4 cijfers van zijn communicator (zie "Inloggen als speler"). Het cookie zegt welke rol iemand heeft.
- **Inloggen als beheerder:** geen accounts, wel één wachtwoord. Het wachtwoord staat in de omgevingsvariabele `APP_PASSWORD` (in productie via het GitHub-secret `APP_SECRETS`). `POST /auth/login` controleert het en zet een `httpOnly`-cookie dat 30 dagen geldig is. Er is geen gebruikerstabel en geen registratie.
  - **Cookie (besluit sprint 1):** naam `questgame_session`, waarde `<verloopmoment-unix>.<hmac-sha256-hex>`. De sleutel is `sha256("questgame-session:" + APP_PASSWORD)`, dus er is geen extra geheim nodig en een ander wachtwoord logt iedereen uit. Vlaggen: `httpOnly`, `SameSite=Lax`, `path=/`, `Max-Age` 30 dagen, `Secure` als `DEBUG` uit staat. Wachtwoord en handtekening worden vergeleken met `hmac.compare_digest`.
  - **Rem:** hooguit 10 mislukte pogingen per minuut, voor alle clients samen (in het geheugen). Daarna geeft elke poging 429, ook die met het goede wachtwoord, tot de oudste fout een minuut oud is. Een rem per IP werkt niet goed achter Traefik, en er is maar één gebruiker.
- **Waarom:** de app draait live op <https://aaronbakker.nl>. Zonder beveiliging kan iedereen hoofdstukken laten genereren (kosten van de Claude API), het speelveld zien (in feite het huisadres) en de controller bedienen.
- **Inloggen als speler:** de QR-code op de communicator opent `/c/<device_id>`. `POST /auth/player-login` met `device_id` en `code` vergelijkt de code met `devices.login_code` (`hmac.compare_digest`) en zet een cookie van 30 dagen met de rol `player` en de `player_id`. Is de communicator nog niet gekoppeld, dan koppelt de backend hem nu (stroom D, stap 3): `devices.player_id`, `players.onboarded_at` en `buddy_element`, vier `guardians`, negen `meters`, de eerste opdracht (`source` `onboarding`) en het bericht "Energie laag!"; daarna `mode` = `low_energy` (retained). Een tweede inlog met dezelfde code geeft alleen een nieuw cookie en publiceert niets. Antwoord: 204 zonder body. Rem: hooguit 10 foute pogingen per minuut **per communicator**, daarna 429.
  - **Wie spreekt wanneer (sprint 5):** de communicator speelt de zin zelf af bij een wisseling van `mode` (ook zonder wifi): `unlinked` → "Niet verbonden. Log in." (ook bij elke opstart in `unlinked`), `low_energy` → "Verbonden. Energie laag.". Dezelfde waarde opnieuw (bijv. na herverbinden) geeft geen stem. De backend stuurt bij koppelen en reset **geen** `play_phrase`; dat zou dubbel spreken. `play_phrase` is er voor beheer, tests en later.
  - **Cookie:** dezelfde vorm als hierboven, uitgebreid met de rol: `<verloopmoment>.<rol>.<player_id of 0>.<hmac>`. Een cookie van vóór deze wijziging geldt als beheerder tot het verloopt.
- **Rechten:** de beheerder mag alles. De speler mag alleen de endpoints onder "Speler: controlescherm en kaart" en `/auth/*`; de rest geeft 403 "Dit mag alleen de beheerder". Vroeger mochten beheerder en speler met hetzelfde wachtwoord alles. Alle endpoints onder `/api/v1` vragen het cookie, behalve `/health` en `/auth/*`; zonder geldig cookie volgt 401 "Log opnieuw in". Dat geldt ook voor de WebSockets `/devices/stream` en `/console/stream`: die accepteren de verbinding eerst en sluiten dan met code `4401`, want een weigering vóór het accepteren komt in de browser aan als 1006. De frontend verbindt daarna niet opnieuw en gaat naar het inlogscherm (of `/start` voor een spelerscherm). Een speler op `/devices/stream` krijgt sluitcode `4403`. Een spelercookie van een speler die niet meer bestaat geldt als niet ingelogd (401).
- **Lokaal:** is `APP_PASSWORD` leeg en staat `DEBUG` aan, dan staat de beveiliging uit. Is `APP_PASSWORD` leeg terwijl `DEBUG` uit staat, dan start de backend niet.
- **Controller:** gebruikt MQTT met een eigen broker-account en merkt niets van het wachtwoord.

Alle paden staan onder `/api/v1`. "Wie mag" is overal: ingelogd (met het wachtwoord).

## Toegang

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| POST | /auth/login | Wachtwoord controleren en het cookie zetten |
| POST | /auth/logout | Het cookie wissen |
| GET | /auth/me | Ingelogd of niet, de rol (`admin`/`player`) en of het wachtwoord aan staat (voor de frontend); nooit 401 |
| POST | /auth/player-login | Inloggen met `device_id` en `code`; koppelt de communicator bij de eerste keer (zie boven) |

## Speelveld (stroom A)

Er is één speelveld, dus de paden hebben geen id. De backend maakt het bij het opstarten aan als het nog ontbreekt. Speelveld 2.0 (sprints 2 en 3) breidt de API uit volgens `.docs/game-design/brainstorm/map-creator/`.

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /play-area | Het speelveld met de grenzen, de basis en alle doelen (met nummer, afstand en richting) en erf-onderdelen |
| PUT | /play-area | Naam, veelhoek, adres, basis, straal en waarschuwingsmarge opslaan; het middelpunt wordt het zwaartepunt en doelen buiten de nieuwe veelhoek gaan uit |
| GET | /play-area/geocode?q= | Adres zoeken via de PDOK Locatieserver (`fq=type:adres`), met Nominatim als reserve (3–200 tekens, hooguit 5 resultaten). Slaat niets op. Via de backend, zodat hij een eigen `User-Agent` zet, Nominatim op 1 verzoek per seconde houdt en het achter het wachtwoord staat |
| POST | /play-area/map/refresh | "Voorstel maken": OSM ophalen rond de basis (Overpass, met een reserveserver), de OSM-laag opslaan en voorgestelde doelen samenvoegen (hooguit 20, alleen binnen de veelhoek; doelen met `user_edited` of `dismissed` blijven ongemoeid). Vervangt `POST /play-area/places/fetch-osm` |
| GET | /play-area/map.svg | De game-map als SVG (schetsstijl, bronvermelding OSM) |
| GET | /play-area/playfield.json | Het speelveld als `playfield.json` (formaat uit de brainstorm, plus veelhoek en cirkel): voor de AI, export en later de controller |
| POST | /play-area/places | Een eigen doel toevoegen (`source` = `custom`), alleen binnen de veelhoek |
| PATCH | /play-area/places/{id} | Een doel aan- of uitzetten, hernoemen, verslepen (`lat`/`lon`) of van soort veranderen; verslepen en aanzetten alleen binnen de veelhoek. Bij een OSM-doel wordt `user_edited` dan `true` |
| DELETE | /play-area/places/{id} | Een doel verwijderen; een OSM-doel wordt `dismissed` en komt niet terug |
| GET | /play-area/yard-features | Alle erf-onderdelen |
| POST | /play-area/yard-features | Een onderdeel uit het palet toevoegen |
| PATCH | /play-area/yard-features/{id} | Verschuiven of vervormen (`geometry`), soort, label, kroonstraal of "Nog controleren" wijzigen |
| DELETE | /play-area/yard-features/{id} | Een onderdeel verwijderen |

### Luchtfoto's en AI-scan (sprint 3)

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /play-area/aerial-photos | De luchtfoto's van het speelveld |
| POST | /play-area/aerial-photos | Een eigen luchtfoto uploaden (jpg, png of webp, hooguit 15 MB); EXIF wordt verwijderd |
| POST | /play-area/aerial-photos/pdok | Een uitsnede van de PDOK-luchtfoto rond de veelhoek ophalen (WMS) en bewaren, direct uitgelijnd |
| GET | /play-area/aerial-photos/{id}/image | Het beeld zelf |
| PATCH | /play-area/aerial-photos/{id} | Uitlijnen (`corners`) of de transparantie wijzigen |
| DELETE | /play-area/aerial-photos/{id} | Foto en bestand verwijderen |
| POST | /play-area/aerial-photos/{id}/scan | De foto door Claude laten scannen; voorgestelde onderdelen komen als `yard_features` met `source` = `ai` en `needs_check` = `true`, alleen binnen de veelhoek |
| POST | /play-area/yard-features/accept-suggestions | Alle AI-voorstellen accepteren (`needs_check` uit) |
| DELETE | /play-area/yard-features/suggestions | Alle AI-voorstellen die nog `needs_check` hebben weggooien |

## Speler: controlescherm en kaart (stroom D en C)

Rol: speler en beheerder. Altijd de speler uit het cookie (de beheerder: de ene speler).

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /console | 409 "Nog geen communicator gekoppeld" zolang er niemand gekoppeld is. Alles voor het controlescherm: `comm_energy`, de wachters (element, status, naam als `revealed_at` gevuld), de meters (stand en, als ze werken, de laatste waarde uit de telemetrie), de open opdracht (met `parent_quest_id`), de laatste 20 berichten, en de communicator (online, laatste contact). Sinds sprint 6 ook `sync` (`receiving` zolang een rondje van de communicator `receiving` is, `chunks_pending` = de ontvangen stukken van dat rondje, gelijk aan #7, en `last_chunk_at`), `series` (`{step, total}` van de reeks na het eerste contact, of `null`) en `fully_charged` (100% en geen open opdracht) |
| POST | /messages/{id}/read | Een bericht als gelezen markeren; 204 zonder body, 404 als het bericht niet bestaat of van een ander is |
| GET | /player-map | De plekken (naam, soort, afstand en richting vanaf de basis; geen adres of coördinaten) en de kleur van het laatste beeld uit Overzij (afgeleid van de energie). 409 zonder veelhoek. De kaart zelf is `GET /play-area/map.svg`, die de speler ook mag ophalen; voor de speler zonder adres (`aria-label` "Kaart van je erf") |
| WS | /console/stream | Alleen een seintje `{"type": "console"}`: direct na het openen, na koppelen, ontkoppelen en reset, na het lezen van een bericht, en bij online/offline of nieuwe telemetrie van de gekoppelde communicator. De frontend haalt dan `GET /console` opnieuw op (één bron van waarheid) |

## Speler en verhaal (stroom B, na de onboarding)

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /player | De ene speler (de backend maakt hem aan als hij ontbreekt), met energie en maatje |
| POST | /player/reset-onboarding | Alleen de beheerder (403 voor de speler). Beheer en tests: speler en communicator terug naar de start (koppeling los, `mode` `unlinked`, wachters, meters, berichten en opdrachten weg, energie 5, `onboarded_at` en `buddy_element` leeg; de code blijft). 204 zonder body. Voor het steeds opnieuw testen van stroom D, ook in E2E-tests |
| PUT | /player | Naam en leeftijd wijzigen |
| GET | /chapters | Alle hoofdstukken, met de quest en de status |
| GET | /chapters/{id} | Eén hoofdstuk met de quest en de pogingen (rondjes) |
| POST | /chapters | Nieuw hoofdstuk en quest laten schrijven door Claude; de quest wordt gecontroleerd tegen de catalogus, met hooguit twee nieuwe pogingen |
| GET | /quest-types | De questcatalogus met de schema's, voor weergave |

## Buiten-periodes en resultaat (stroom C, beheer)

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /outings | De rondjes, nieuwste eerst (`started_at`, dan `id` aflopend), met het resultaat; pagineren met `limit` (standaard 20, max 100) en `offset`; filter `device=<device_id>`. Antwoord `{items, total}` |
| GET | /outings/{id} | Eén rondje met het resultaat, de opdracht, `chunks_received` en een tijdlijn (activiteit en buiten-score per minuut) |
| POST | /outings/{id}/evaluate | Opnieuw berekenen, bijv. na het aanpassen van de formule; verandert alleen de meting, `fraction` en `passed`, nooit de energie of de opdracht. Antwoord: het rondje |

Alleen de beheerder (403 voor de speler). De logstukken zelf komen binnen via MQTT (`log_chunk`), niet via de REST-API. Live: `{"type":"outing","device_id","outing_id","status","chunks_received"}` op `/devices/stream` na elk opgeslagen stuk en elke statuswissel.

## Metingen (beheer, besluit 2026-11-14)

Zie [09-metingen.md](09-metingen.md). Alleen de beheerder (403 voor de speler).

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| GET | /metrics/now | De tegels: communicator, energie (met de laatste `energy_changed`), open opdracht, batterij, sensoren die niet `ok` zijn |
| GET | /metrics/timeline | `device`, `from`, `to` (geen grens), `resolution` (`minute`, `15m`, `hour`, `day`; standaard gekozen uit de periode). Antwoord: `sensors` (per tijdvak de waarden uit `sensor_minutes` en de telemetrie), `derived` (buiten-score, renstukken, rondjes met status), `game` (`game_events` in de periode plus de stand bij `from`) en `upcoming` (de opdrachten die hierna komen, in volgorde, met beloning) |
| GET | /settings/game | De actieve versie met per instelling waarde, standaard, bereik, eenheid en groep |
| GET | /settings/game/versions | Alle versies met notitie en de wijzigingen ten opzichte van de vorige |
| POST | /settings/game/preview | `{values, from?, to?}`: alle (of de gekozen) rondjes opnieuw berekenen zonder op te slaan. Antwoord per rondje oud en nieuw: buitenseconden, renstukken, `fraction`, `passed` |
| PUT | /settings/game | `{values, note, recalculate: "none" \| "all"}`: nieuwe actieve versie; bij `all` worden alle afgesloten rondjes opnieuw berekend (als `POST /outings/{id}/evaluate`: niet de energie of opdrachten). Antwoord: de versie en het aantal herberekende rondjes |
| POST | /settings/game/versions/{version}/restore | Een oude versie terugzetten als nieuwe versie |

Live: `{"type":"game_event", ...}` op `/devices/stream` bij elke spelgebeurtenis, naast de bestaande berichten `outing` en `log_chunk`. Een waarde buiten het bereik geeft 422 met per veld de toegestane waarden. Bij `recalculate: "all"` terwijl een rondje nog `receiving` is, slaat de backend dat rondje over en meldt het aantal.

## Communicator (beheer)

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| PUT | /devices/{device_id}/login-code | De code van 4 cijfers kiezen of wijzigen (precies 4 cijfers, uniek; 409 "Deze code is al in gebruik"); `null` wist de code. De koppeling blijft; het antwoord is het apparaat |
| POST | /devices/{device_id}/unlink | De koppeling met de speler losmaken; `mode` wordt `unlinked` (alleen gepubliceerd bij een wisseling). 204, ook als hij niet gekoppeld was. De gegevens van de speler blijven; opnieuw beginnen is `POST /player/reset-onboarding` |
| PUT | /devices/{device_id}/compass | Kompas (sprint 5b): `{"mode": "off" \| "north" \| "quest"}` opslaan en retained publiceren op `compass`; het antwoord is het apparaat |
| POST | /player/test-quest | Testopdracht (sprint 5b): `{"place_id", "radius_m"}` (5–30, standaard 10). Een open opdracht wordt `cancelled`; er komt een `go_to_place`-quest met `source` `test`, en het kompas van de gekoppelde communicator(s) wijst naar de plek. 201 met `{id, place_id, place_name, radius_m, instruction}` |
| DELETE | /player/test-quest | De open testopdracht wordt `cancelled` en het kompas opnieuw gepubliceerd; een andere open opdracht blijft. 204, ook als er niets te stoppen was |

De drie kompas-endpoints zijn alleen voor de beheerder (403 voor de speler). Het kompas wordt ook opnieuw gepubliceerd bij koppelen (eerste spelerlogin), ontkoppelen, reset, een nieuw apparaat, het verslepen of verwijderen van de plek van de open opdracht, en na elke verbinding met de broker.

`GET /devices/{id}` geeft ook `login_code`, `player_id`, `mode` en `compass` (`{mode, target}`, zie [04](04-datamodel.md)). Het commando `play_phrase` (via `POST /devices/{id}/commands`) antwoordt `invalid_args` voor een sleutel die niet in de lijst zinnen van het contract staat, en `not_found` voor een geldige zin waarvan het WAV-bestand op de communicator ontbreekt (met een korte piep).

## Kalibratie

| Methode | Pad | Doel |
| :--- | :--- | :--- |
| POST | /devices/{device_id}/recordings | `record_raw` starten met `label` (`run`/`walk`/`still`) en `seconds` (10–60) |
| GET | /devices/{device_id}/recordings | De opnames; met `?format=csv` als CSV om drempels af te stellen |

## Wat er al is

De bestaande endpoints onder `/devices` (lijst, aanmaken, verwijderen, wachtwoord vernieuwen, metingen, commando's) blijven, nu achter het wachtwoord. Live updates lopen via de bestaande WebSocket `/devices/stream`, uitgebreid met berichten van het type `outing` (stuk binnen, rondje berekend; sprint 6) en `log_chunk` (een stuk binnen, met `duplicate`).

## Bewust weggelaten

Speelvelden of spelers aanmaken en verwijderen: er is er telkens één.

## Foutcodes

| Status | Wanneer | Tekst voor de gebruiker |
| :--- | :--- | :--- |
| 401 | Geen of verlopen cookie, of een fout wachtwoord | "Wachtwoord onjuist" / "Log opnieuw in" |
| 401 | Een foute spelercode (of het apparaat heeft nog geen code) | Geen tekst: de vakjes schudden en worden leeg |
| 403 | Een speler op een beheer-endpoint | "Dit mag alleen de beheerder" |
| 404 | Inloggen als speler met een onbekende communicator | "Deze communicator kennen we niet. Vraag het aan wie je communicator bewaart." |
| 409 | Het controlescherm zonder gekoppelde communicator | "Nog geen communicator gekoppeld" |
| 409 | De spelerkaart zonder veelhoek | "De kaart is nog niet klaar." |
| 409 | Een code kiezen die een ander apparaat al heeft | "Deze code is al in gebruik" |
| 409 | Een testopdracht zonder gekoppelde communicator | "Er is geen communicator gekoppeld." |
| 404 | Een testopdracht naar een plek die niet bestaat of verborgen is | "Deze plek bestaat niet meer." |
| 404 | Het kompas instellen van een apparaat dat niet bestaat | "Dit apparaat bestaat niet meer." |
| 404 | Hoofdstuk, quest, plek, erf-onderdeel of luchtfoto bestaat niet | "Niet gevonden" |
| 404 | `GET /outings/{id}` of `POST /outings/{id}/evaluate` voor een rondje dat niet bestaat | "Dit rondje bestaat niet meer." (#7 met "Terug naar Rondjes"; bij opnieuw berekenen een toast) |
| 409 | Opnieuw berekenen terwijl het rondje nog `receiving` is | "Dit rondje loopt nog. Wacht tot alle stukken binnen zijn." (toast; de knop staat dan ook uit) |
| 422 | `GET /outings` met `limit` > 100 of `offset` < 0 | "Controleer de invoer" (de frontend stuurt alleen geldige waarden) |
| 409 | Voorstel maken, de kaart opvragen of een doel, onderdeel of luchtfoto toevoegen zonder veelhoek | "Teken eerst je speelveld" |
| 409 | Een luchtfoto scannen die nog niet is uitgelijnd | "Leg de luchtfoto eerst op de goede plek" |
| 409 | Nieuw hoofdstuk terwijl er nog een quest `open` of `sent` staat | "Maak eerst de huidige quest af" |
| 409 | Quest versturen die al `completed` is | "Deze quest is al gehaald" |
| 422 | Ongeldige grens (geen geldige veelhoek, zelfsnijdend of groter dan 25 km²) of parameters buiten de grenzen | "Controleer de invoer" (bij de grens met de reden erachter) |
| 422 | Een doel toevoegen, verslepen of aanzetten buiten de veelhoek | "Deze plek ligt buiten het speelveld" |
| 422 | Een erf-onderdeel met een geometrie die niet bij de soort past, of een straal of marge buiten de grenzen | "Controleer de invoer" |
| 413 | Een luchtfoto groter dan 15 MB | "De foto is te groot (hooguit 15 MB)" |
| 415 | Een upload die geen jpg, png of webp is | "Dit bestand is geen foto" |
| 429 | De inlogrem is bereikt | "Te veel pogingen, wacht een minuut" |
| 429 | De rem per communicator bij inloggen als speler | "Wacht even en probeer het opnieuw" |
| 502 | Claude geeft na de nieuwe pogingen geen bruikbaar antwoord | "Het verhaal kon niet worden gemaakt, probeer het later opnieuw" |
| 502 | Overpass faalt of is te traag (60 s, ook de reserveserver) | "De kaart kon niet worden opgehaald, probeer het later opnieuw" |
| 502 | PDOK en Nominatim falen of zijn te traag (10 s) | "Het adres kon niet worden gezocht, probeer het later opnieuw" |
| 502 | De PDOK-luchtfoto kan niet worden opgehaald (sprint 3) | "De luchtfoto kon niet worden opgehaald, upload er zelf een" |
| 502 | Claude geeft bij de scan geen bruikbaar antwoord (sprint 3) | "De foto kon niet worden gescand, probeer het later opnieuw" |
| 503 | De controller is offline bij versturen | "De controller is niet verbonden" |
| — | Open-Meteo faalt (10 s) bij het berekenen van een rondje | Geen fout: de score zonder weer; #7 toont "Zonder weergegevens berekend" |
| — | Een ongeldig logstuk (MQTT) | Geen bevestiging; een waarschuwing in de backendlog |
