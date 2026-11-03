---
bijgewerkt: 2026-10-27
eisen: [HW-15]
besluiten:
  - .docs/hardware/brainstorm/hardware-stack/besluit.md
  - .docs/hardware/brainstorm/behuizing-basis/besluit.md
---

# Behuizing

## Samenvatting
Startpunt voor de 3D-ontwerpschets van de communicator: een **dichte koker** van ~200 mm lang, ~40 mm buiten en **~34 mm binnen**, met een **chassis** (FireBeetle + 18650) dat erin schuift, zoals de greep van een zaklamp. Richting: schets C · Expeditiemodel, maar de maten komen uit de onderdelen. De indeling staat in [`behuizing-basis`](../brainstorm/behuizing-basis/besluit.md). Het Fusion-design "Communicator behuizing v0" is een verkennende test, geen basis. Dit document bevat de maten van alle testset-onderdelen, de speling voor kabels en een voorlopige lengte-indeling. Maten met "schatting" meten we na levering met een schuifmaat.

## Onderdelen
Maten in mm, lengte × breedte × hoogte. **Bron** = datasheet of winkelpagina; **schatting** = niet gepubliceerd.

| Onderdeel | L × B × H (mm) | Status | Plek in de staaf | Let op |
| :--- | :--- | :--- | :--- | :--- |
| FireBeetle 2 ESP32-S3-U | 60 × 25,4 × ~6 (zonder headers) | L×B bron, H schatting | schacht | Met pinheaders + Dupont-stekkers ~15 mm extra hoogte. Externe wifi-antenne (U.FL) aan kabel, maat na levering meten |
| Camera OV2640, 75 mm-flex | module ~8,5 × 8,5 × ~6, lens Ø ~8; flex 75 × ~8 | schatting | punt van de kop, door het gat van de led-ring | Helder krasvast venster; ook lichtmeter. Flex niet scherp knikken (buigstraal ≥ 2 mm) en niet over de GPS-antenne |
| Beweging + kompas (ADA-5543) | ~26 × 18–23 × ~5 | schatting (Adafruit noemt geen maat) | ringzone, tussen mic en speaker | Kompas zo ver mogelijk van de speakermagneet en batterijstroom; nog uitwerken |
| Temp/vocht SHT41 (ADA-5776) | 25,5 × 17,6 × 4,8 | bron | achterkant, ventilatie in de zijkant van de dop | Thermisch gescheiden vakje |
| ~~Licht/UV LTR390 (ADA-4831)~~ | – | **vervallen 2026-10-27** | – | De camera meet het licht; het UV-venster vervalt |
| Batterijmeter MAX17048 (ADA-5580) | 25,7 × 20,3 × 7,2 | bron | bij de batterij | 2× JST-PH + 2× Qwiic steken uit |
| microSD-breakout (ADA-254) | 31,85 × 25,4 × 3,75 (zonder header) | bron | schacht | Kaart bereikbaar via de **achterkant**: verlengflex (testset) of later een slot op het eigen bord |
| ~~Draairing Modulino Knob~~ | 41 × 26 × 26 | **vervallen 2026-10-27** | – | Past niet in Ø34; zie de open vraag over draairing of keypad |
| Keypad 1x4 (Tinytronics 001341) | ~69 × 20 × ~1, lint ~10 breed | schatting, na levering meten | bovenkant schacht | Vlak plateau ~22 mm breed, sleuf ~12 × 2 mm voor het lint |
| Microfoon M5Stack PDM Unit | 24 × 24 × 13 (met behuizing) | bron | ringzone boven, achter het rooster | Kanaaltje naar het rooster, niet naast de speaker |
| Versterker MAX98357 (DFR0954) | 18 × 18 × ~3 | L×B bron | ringzone onder, bij de speaker | Speakeraansluiting PH2.0 |
| Speaker 8 Ω 2 W | **37 × 18 × 9**, met lipjes 55 lang (gemeten 2026-11-01) | gemeten | **V4: rechterwand van het Onderstuk** (zie onder) | Kabel 45 cm; geluid door gaatjes in de schaal |
| GPS L76K (Gravity) | 37 × 27 × ~8 | L×B bron | bordje in de schacht | Antenne via IPEX-kabel: maat na levering meten. **~45° schuin in de kop naast de camera**, niet achter de led-ring; nog buiten testen |
| Led-ring SK6812, 8 leds | Ø 32 buiten, Ø 16 binnen, ~3,5 dik | Ø bron | in de kop | Camera door het gat in het midden; koperlagen schermen de GPS af |
| 18650 XTAR 3500 mAh | Ø 18,4 × 69 | bron | onderste schacht, naast het bord | Langer dan standaard 18650 |
| 18650-houder met draden | ~77 × 21 × 19 | schatting | onderste schacht | In het eindapparaat vervangen door een vaste cel met lipjes |
| Microswitch (duimknop) | in huis | zelf meten | bovenkant schacht, bij het keypad | 3D-geprinte knopkap erover |
| ~~Pixel-leds (symbolen)~~ | – | **vervallen 2026-10-27** | – | Symboolstrook vervallen (besluit Sybolt) |
| Schuifschakelaar | ~9 × 4 × 4 (typisch) | schatting | achterkant, verzonken in de zijkant van de dop | Verzonken tegen per ongeluk uitzetten |

## Opbouw

### Speling en kabels
- **Qwiic- en Dupont-stekkers** steken ~5–8 mm uit het bordje en hebben ~10 mm buigruimte nodig. Reken per aansluiting ~10 mm extra.
- **Breedte:** alles is smaller dan 34 mm. Het breedst zijn de GPS (27 mm) en de FireBeetle/microSD (25,4 mm).
- **Naast elkaar:** een bord van 25 mm en de 18650 passen naast elkaar in 34 mm, met ~10 mm hoogte over voor het bord met onderdelen. Met Dupont-stekkers op de pinnen past dat **niet**. Voor de testset is een open testframe of een iets dikkere koker handiger; het eindapparaat krijgt het eigen, plattere bord.

### Lengte-indeling (voorlopig, van punt naar achterkant; akkoord Sybolt 2026-10-27)

| Zone | Lengte (mm) | Wat |
| :--- | ---: | :--- |
| Punt + kop | ~45 | Helder venster, camera door het gat van de led-ring, led-ring in doorschijnende kap, GPS-patch ~45° schuin naast de camera; beugels zonder metaal |
| Ringzone (vaste band) | ~30 | Rooster: microfoon boven, kompas ertussen, speaker + versterker onder |
| Schacht | ~110 | Bovenop keypad 1x4 en duimknop; binnen het chassis met FireBeetle + 18650, batterijmeter, microSD |
| Achterkant | ~15 | USB-C en microSD op het eindvlak; aan/uit verzonken en SHT41-ventilatie in de zijkant; koordoog |
| **Totaal** | **~200** | |

*Vervallen 2026-10-27: de zone "bovenkant kop" met licht/UV-venster, de draairing en de symboolstrook.*

## Voor de implementatie
- Veiligheid voor kinderen: geen scherpe randen, geen losse kleine onderdelen, batterijvak alleen met gereedschap open.
- Kompas na inbouw kalibreren; speakermagneet zo ver mogelijk ervandaan.
- Camera achter een helder, krasvast venster; leds van de kop niet in de lens laten schijnen. Temp/vocht in een eigen geventileerd vakje.
- GPS-patch niet achter de led-ring of onder de camera-flex; geen metaal in de beugels om de kop.

## Nog open
- Maten met "schatting" of "meten" na levering met een schuifmaat controleren.
- Materiaal en model van het cameravenster.
- GPS-plaatsing buiten testen: satellieten en SNR, in de holster en in de hand.
- Kompas ten opzichte van de speakermagneet in de ringzone.
- Indeling van het eindvlak (USB-C, microSD, koordoog) en welk microSD-verlengkabeltje.
- Ventilatiesleufjes en spatwaterbestendigheid (HW-15).
- Vorm van het speakerrooster en het mic-kanaaltje.
- Holster, oog voor polskoord en stootrand.
- Materiaal: PETG voor de koker, TPU voor de stootrand?
- Testframe voor de testset vóór het eigen bord er is.

## Speaker (V4, 29-10-2026)

Besluit Sybolt, uitgewerkt in Fusion-document "Communicator V4" (plaatshouder "PH Speaker R"):
- **Eén speaker** 37 × 18 × 9 mm (55 met lipjes, vast met 2× M2-insert), 8 Ω (past bij de MAX98357A, gemaakt voor 4–8 Ω). Twee speakers vond Sybolt overbodig.
- **Plek:** in de **rechterwand (+X) van het Onderstuk**, naast de batterijhouder, **zo laag mogelijk** (Y −11 tot 7; daaronder begint de afgeronde hoek van de greep), Z 23,5–60,5 (voorbij de ronde achterzone). Kort bij de versterker (ook rechts), ver van het kompas (> 100 mm).
- **Batterijhouder 3 mm uit het midden naar links** (−X): rechts 11,0 mm vrij, links 5,0 mm.
- **Greep blijft 42 mm** breed; de vorm van E verandert niet.
- **Speling 0,5 mm** rondom de speaker (naar de houder en naar de binnenkant van de schaal).
- **Geluid door gaatjes in de schaal**; het membraan wijst naar buiten.
- **Dekselschroeven** van het batterijvak aan de rechterkant komen achter de speaker (Z ≥ 61), niet ernaast.

