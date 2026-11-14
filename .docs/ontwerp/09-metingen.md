# Metingen (beheer)

Besluit van 2026-11-14, uit een brainstorm met de beheerder (2026-11-13). Schets met voorbeelddata: [`schetsen/metingen.html`](schetsen/metingen.html) (ook als artifact: https://claude.ai/artifact/MvmQgjxRFZkeC73XpQhf9d). Het scherm is **#12 Metingen** in [06-schermen.md](06-schermen.md); de bouwvolgorde staat in [sprint 6b](../sprints/overzicht.md).

## Waarom

De metingen staan nu verspreid over #6/#7 Rondjes en #9 Apparaten. De regels die bepalen wat een meting betekent voor het spel staan vast in de code (buiten-score, renstukken, energie), in een omgevingsvariabele (`OUTING_CLOSE_INDOOR_MINUTES`) of in de firmware (de drempels voor rennen). De beheerder, die ook de ontwikkelaar is, wil op één pagina:

1. **zien** wat alle sensoren registreren;
2. **begrijpen** wat dat betekent voor het spel: de meters, de opdracht die geldt en de opdrachten die eraan komen;
3. **bijstellen**: de spelinstellingen aanpassen op basis van wat hij ziet.

Doel en volgorde (besluit): de pagina dient zowel het **afstellen van de metingen** (klopt "buiten" en "rennen"?) als de **spelbalans** (energie per opdracht). Afstellen gaat eerst, omdat rennen herkennen het grootste risico van de PoC is en sprint 7 dit gereedschap nodig heeft.

## Besluiten

| # | Besluit |
| :--- | :--- |
| 1 | Eén pagina **Metingen** (`/metingen`), alleen voor de beheerder, met een rij tegels "Nu" en daaronder **één tijdlijn**. |
| 2 | De tijdlijn heeft **één tijdas** met drie lagen onder elkaar: **Sensoren** (wat de communicator meet), **Afgeleid** (wat de backend ervan maakt) en **Spel** (wat het kind merkt). Zo zie je recht onder een meting wat die betekende voor de meters. |
| 3 | Elke sensor heeft een eigen baan met een eigen schaal (nooit twee schalen in één baan). Drempels en het weer van Open-Meteo staan als stippellijn in de baan. |
| 4 | Sensorwaarden staan op het **moment van meten**; het spel verandert pas als de log binnen is en het rondje is beoordeeld. Verticale lijnen ("log binnen", "beoordeeld") maken dat verschil zichtbaar. |
| 5 | Opdrachten die nog komen hebben geen tijd. Ze staan in een kolom **Hierna** rechts van "nu", in volgorde, met de energie die ze opleveren. |
| 6 | **Geen tijdgrens:** alle data blijft bewaard (de logstukken en metingen worden niet meer na 30 dagen gewist), en een nieuwe spelinstelling kan op **alle** rondjes worden toegepast, ook de oudste. |
| 7 | Spelinstellingen staan in de database, in **versies**. Eerst een **proefberekening** (wat verandert er per rondje), dan opslaan. Elk rondje onthoudt met welke versie het is berekend. |
| 8 | Herberekenen verandert, zoals nu bij `POST /outings/{id}/evaluate`, de meting, `fraction` en `passed`, **niet** de energie of de opdrachten. Of de energie achteraf mag meeveranderen is een open vraag (`.docs/open-vragen/energie-na-herberekenen.md`). |

## De pagina

### Tegels "Nu"

Communicator (online/offline, laatste contact, firmware), communicatie-energie (met de laatste wijziging en waardoor), open opdracht (met plek in de reeks en de beloning), batterij (met een schatting van de looptijd) en sensoren (aantal onderdelen dat niet `ok` is, met het eerste als tekst). Een klik op een tegel springt naar de bijbehorende baan of naar #9.

### Tijdlijn

| Laag | Baan | Bron | Weergave |
| :--- | :--- | :--- | :--- |
| Sensoren | Activiteit (stil, lopen, rennen) | log, per seconde | strook in drie tinten |
| | Stappen per minuut | log | lijn |
| | GPS-satellieten | log (`gps_sats`) | lijn, drempel 6 |
| | Thuis-wifi | log (`wifi_rssi`) | lijn, drempel −80 dBm; gat = "niet gezien" |
| | Temperatuur | log (`temp_c`) | lijn, met het weer als stippellijn |
| | Luchtvochtigheid | log (`humidity`) | lijn, met het weer als stippellijn |
| | Batterij | log (`battery_pct`) | lijn |
| | Afstand tot doel | log (`target_distance_m`) | lijn, alleen bij een doel |
| | Overige telemetrie (geluid `mic_db`, koers `heading_deg`, kanteling `tilt_deg`, …) | telemetrie | lijn per meting; standaard dichtgeklapt |
| Afgeleid | Buiten-score | berekend per minuut | lijn, drempel "buiten" |
| | Binnen of buiten | idem | strook |
| | Renstukken | berekend uit de activiteit | blokjes, "telt mee" of "te kort" |
| | Rondje | `outings` | balk van begin tot einde, gestippeld tot het beoordeeld is; klik opent #7 |
| Spel | Communicatie-energie | `game_events` | trap van 0–100%, met de wijziging bij de stap ("35% → 60%") |
| | Opdracht | `quests` + `game_events` | balk per opdracht in de kleur van de uitkomst (gehaald, deels, open, afgebroken) |
| | Verhaal | `messages`, `guardians.revealed_at` | punt per bericht of onthulling |
| | Communicator (kop) | `game_events` (`mode`) | strook: niet verbonden, energie laag, verbonden |

- **Over de hele hoogte:** een rondje is groen gearceerd; verticale lijnen bij "log binnen" en "beoordeeld"; een rode lijn bij "nu".
- **Hover:** een kruisdraad met alle waarden van die minuut: sensoren, weer, buiten-score, energie en opdracht.
- **Periode:** 1 uur, Vandaag, 7 dagen, Alles, plus vorige/volgende en een datumkiezer. Tot een dag: per minuut. Bij een langere periode worden de sensorbanen gemiddelden (en min/max als vlak) per 15 minuten, uur of dag; de spelbanen blijven per moment.
- **Banen** zijn in en uit te klappen; de keuze blijft bewaard in de browser.
- **Live:** nieuwe logstukken, metingen en spelgebeurtenissen komen binnen via de bestaande WebSockets (`/devices/stream`); "nu" schuift mee.
- **Apparaat:** één communicator in de PoC; met meer apparaten een keuzelijst.
- **Zonder data:** "Nog geen metingen. Zet de communicator aan of start de simulator."

### Tab Instellingen

Alle spelinstellingen in groepen, elk met de huidige waarde, de standaard, een bereik, een eenheid en een uitleg in gewone taal:

| Groep | Instellingen (nu in de code) |
| :--- | :--- |
| Buiten-score | satellieten volledig (≥ 6) en half (3–5); wifi-grens (−80 dBm); temperatuurmarge (3 °C); vochtmarge (15 %-punt); de vier gewichten (0,35 / 0,35 / 0,2 / 0,1); buiten vanaf (0,50) |
| Rondjes | sluiten na binnenminuten op rij (5); gat dat erbij hoort (2 min); kortste rondje (2 buitenminuten); stilte voordat een rondje sluit (10 min) |
| Renstukken | marge op de duur (2 s); gaten binnen een renstuk of stilstuk (2 s) |
| Energie | startenergie (5); eerste opdracht (+30); de reeks "verder opladen" met per stap de opdracht en de beloning (+25, +15, +25); grens voor het eerste contact (35) |
| Rennen herkennen (firmware) | stappentempo voor rennen (2,5/s) en lopen (0,8/s); later de drempels uit de kalibratie. Gaan naar de communicator; zie "Firmware" hieronder |

- **Proefberekening:** "Proberen" berekent alle rondjes (geen tijdgrens; met een filter op periode) opnieuw met de gewijzigde waarden, zonder iets op te slaan. Per rondje: buitentijd, renstukken, `fraction` en gehaald, oud tegenover nieuw, met de rondjes die van uitkomst veranderen bovenaan. De tijdlijn kan de proefwaarden als tweede, gestippelde lijn tonen in de banen Buiten-score en Renstukken.
- **Opslaan** maakt een nieuwe versie met een korte notitie ("wifi-grens naar −75"). Daarna de keuze "Alleen nieuwe rondjes" of "Ook alle bestaande rondjes opnieuw berekenen".
- **Versies:** een lijst met datum, notitie en wat er veranderde; "Terugzetten" maakt een nieuwe versie met de oude waarden.
- Een veld buiten zijn bereik wordt geweigerd met de uitleg welke waarden mogen.

## Firmware: de drempels voor rennen

De indeling stil/lopen/rennen gebeurt op de communicator, omdat ruwe beweging buiten niet bewaard wordt. De drempels komen daarom van de backend naar de communicator: een retained bericht `settings` met de actieve waarden (versie en drempels), dat de communicator in NVS bewaart en meteen gebruikt, ook zonder wifi. Elk logstuk vermeldt de versie waarmee de activiteit is ingedeeld. Een nieuwe drempel geldt dus alleen voor nieuwe metingen; oude activiteit kan niet opnieuw worden ingedeeld (wel de rest van de berekening). Contract, backend, firmware en simulator veranderen samen (skill `device-koppeling`). Deze plak wacht op sprint 7, plak 20.

## Gegevens en bewaren

- **Geen tijdgrens:** `LOG_KEEP_DAYS` en `TELEMETRY_KEEP_DAYS` krijgen als standaard `0` = nooit opruimen. Schatting: een paar uur per dag geeft enkele honderden MB per jaar; dat past op de hobbyserver en in de dagelijkse back-up. De waarde blijft instelbaar voor als het te groot wordt.
- **Snel bij lange periodes:** een tabel met minuutwaarden per apparaat (`sensor_minutes`), bijgewerkt bij elk logstuk, zodat 7 dagen of "Alles" niet steeds alle stukken hoeft te lezen.
- **Spelgebeurtenissen:** de energie heeft nu geen geschiedenis (alleen `players.comm_energy`). Een tabel `game_events` legt elke wijziging vast; bestaande rondjes, opdrachten en berichten worden er één keer in overgezet.
- Privacy verandert niet: er komen geen posities bij, en de pagina is alleen voor de beheerder.

## Datamodel, API en schermen

Zie [04-datamodel.md](04-datamodel.md) (`game_settings`, `game_events`, `sensor_minutes`, `outing_results.settings_version`), [05-api-en-toegang.md](05-api-en-toegang.md) (sectie "Metingen") en [06-schermen.md](06-schermen.md) (#12).

## Buiten de scope

- Alarmen of meldingen bij afwijkende metingen.
- Exporteren anders dan de bestaande CSV van de kalibratie.
- Meerdere spelers naast elkaar vergelijken.
