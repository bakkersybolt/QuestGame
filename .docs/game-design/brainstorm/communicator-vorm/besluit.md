---
aangemaakt: 2026-10-27
status: besloten
onderwerp: vorm van de communicator (ontwerp E, Wachtersbaken) en de verhaalfuncties
antwoord_op:
  - .docs/hardware/design-docs/ontwerpbrief-vorm.md
  - .docs/open-vragen/nieuwe-vorm-communicator.md
  - .docs/open-vragen/draairing-of-keypad-communicator.md
herziet:
  - .docs/game-design/brainstorm/communicator/besluit.md
schetsen:
  - https://claude.ai/artifact/7Z1pBJkV3VBo8EBGs6dtxT
  - .docs/game-design/brainstorm/communicator-vorm/schetsen-vormen.html
vastgelegd_in: []
---

# Vorm van de communicator: besluit

## Vraag
De ronde staaf van Ø40 (schets C, Expeditiemodel) bleek in Fusion te krap: onderdelen < 1 mm van de wand, de GPS-patch past niet in de kop, het keypad vraagt een plateau en de ringzone wordt dun. De hardware-assistent vroeg in de ontwerpbrief om 3–4 speelsere vormen. Tegelijk moesten we oplossen wat er verviel (draairing en symboolringen): hoe stem je af op een wachter, en hoe zie je welke wachters gewekt zijn?

## Besluit
De communicator wordt ontwerp **E · Wachtersbaken**: een combinatie van schets A (Wachterlantaarn) en B (Hoornpeiler). De schetsen A–D blijven bewaard als **backup** (zie "Overwogen en afgewezen").

Kort:
- **Ronde baken-kop van melkglas** die rondom gloeit en met de 8 leds ook als **kompas** de richting wijst.
- **Verdiepte camera** in de punt, zonder venster.
- **Taille** tussen kop en greep.
- **Twee gelijke oren:** het **GPS-oor** boven (vóór de duimknop) en het **aansluit-oor** onder, met de stekkerrij om te **repareren**.
- **Greep rond met platte boven- en onderkant**, keypad bovenop.
- **Schroefdop** achterin over USB-C en aan/uit.
- **Geen koordoog.**

## Ontwerp E in maten

Lengte **205 mm**. Zones van punt naar achter:

| Zone | Lengte | Buitenmaat | Wat erin zit |
| :--- | ---: | :--- | :--- |
| Kop | 46 mm | Ø48 | Verdiept deksel met camera, melkglasrand met 8 vakken, led-ring Ø32, kompas |
| Taille | 36 mm | Ø36 (smalste punt) | Microfoon (één kant), temp/vocht SHT41 (andere kant); GPS-oor boven, aansluit-oor onder |
| Greep | 101 mm | 42 × 38 (rond, plat boven en onder) | FireBeetle, 18650, speaker op zijn kant, duimknop, keypad. Binnen ~37 × 33 |
| Achter | 22 mm | Ø40 | Vaste achterwand met USB-C, aan/uit, microSD; daarover de schroefdop |

### Per onderdeel

| Onderdeel | Plek en vorm | Waarom |
| :--- | :--- | :--- |
| **Punt / camera** | Geprint deksel met een **verdiepte kom van ~10 mm**; de lens zit onderin met een afdichting. Geen venster. De camera zit in een **dicht buisje** door de lichtkamer. | Lens beschermd tegen stoten, krassen en zijlicht. Makkelijk te printen (kom naar boven, geen support). Cameraflex wordt korter: ~63 mm in plaats van ~72 (flex is 75 mm). Geen afvoergleuf (besluit Sybolt). |
| **Melkglaskop (baken)** | Ronde rand van **wit PETG/PLA** rond de led-ring, met binnenin **8 vakken** (lichtschotten), één per led. | De kop gloeit rondom in de wachterkleur; door de vakken lopen kleuren niet door elkaar en kan één vak de richting tonen. Geen achtkant nodig, rond is genoeg (besluit Sybolt). |
| **GPS-oor** | Vin van schets A, **boven op de taille, direct vóór de duimknop**. Het schuine vlak (45°) kijkt naar **voren-boven**. Geen metaal of metallic verf. | Werkt in de hand (horizontaal) én in de holster (verticaal). Beschermt de duimknop tegen per ongeluk indrukken. |
| **Aansluit-oor** | **Onder**, gespiegeld aan het GPS-oor. Op de zijkant een **schuifklep** in rails (geen scharnier); daarachter een **Dupont-header 1x10** met genummerde gaatjes 1–10. | Evenwichtig apparaat. In de hand ligt de wijsvinger ertegen (vingersteun). Buiten het chassis, dus geen ruimteprobleem. |
| **Microfoon** | In de taille, aan één kant, achter een rooster van kieuwen. | Ver van de speaker. |
| **Temp/vocht (SHT41)** | In de taille, **tegenover de microfoon**, achter eenzelfde rooster, in een **eigen kamertje** met een scheidingswand. | Boven de holster en vóór de hand: in de buitenlucht. Wel ~15 mm van de FireBeetle, dus afschermen tegen de warmte. |
| **Kompas** | Onder in de kop, achter de lichtkamer. | ~60 mm van de speakermagneet, ~80 mm van de accu. |
| **Speaker (52 × 18 mm)** | **Op zijn kant in de lengte naast de FireBeetle**, onder het keypad. Geluid door **gleufjes in de zijkanten van het knoppenpaneel**. | Past niet achterin. Naast het bord is ~11 mm over; de dikte van de speaker bepaalt of het past. |
| **Duimknop** | Bovenop, direct achter het GPS-oor. | Met de duim te vinden; het oor is een voelbaar herkenningspunt. |
| **Keypad 1x4** | Op de platte bovenkant van de greep (~70 × 22 mm), achter de duimknop. | Plat vlak zonder plateau. |
| **Greep** | Rond met een **platte boven- en onderkant**, 42 × 38 mm. | Plek voor het keypad, rolt niet weg, goed in een kinderhand. |
| **Achterkant** | **Schroefdop** die je met de hand afdraait (grove geprinte draad, bijv. 3 mm spoed, PETG, O-ring). Daaronder een **vaste achterwand** met USB-C, aan/uit en microSD, met schroeven vast. | Laden zonder gereedschap; het batterijvak gaat alleen met gereedschap open. Geen ventilatie meer achterin, dus de holster mag onderaan dicht. |
| **Koordoog** | **Vervalt** (besluit Sybolt). | Vervangt het polskoord uit het eerdere communicator-besluit. |

### Opbouw en naden
1. Buitenschaal (taille + greep) is één print, staand geprint; de twee oren worden meegeprint (45°-vlakken).
2. Het chassis met alle elektronica schuift er van achteren in.
3. De kop (melkglasrand met vakken + verdiept deksel) schroeft vooraan aan het chassis.
4. De achterwand schroeft achteraan vast (gereedschap); de schroefdop draait daaroverheen.
5. De schuifklep van het aansluit-oor loopt in rails en zit aan een kort koordje, zodat hij niet zoekraakt.

### Holster
Kop omhoog; alleen de achterste ~70 mm zit erin. De kop, het GPS-oor en het aansluit-oor blijven erboven. De holster mag onderaan dicht.

## Kaders
- **Wel:** een uitvindersapparaat van de wachters; techniek in eigen "oren" buiten het chassis; geprinte delen zonder metaal rond de GPS; schuifklep in plaats van scharnier.
- **Niet:** losse kabels aan de buitenkant; een kop met zes oren (te breed, haakt, dekt de gloed af); een venster voor de camera; een koordoog.

## Uitwerking voor gameplay en verhaal

### Het apparaat in het verhaal
De wachters hebben de communicator **lang geleden in Overzij gemaakt** om met onze wereld te praten en **energie naar Overzij te sturen**. Bij de oversteek ging hij **kapot**. In gesprekken met de wachters blijkt dat sommige functies niet werken; het kind moet ze **repareren**. Geen nieuw personage.

### Repareren = vrijspelen
- Achter de klep van het aansluit-oor zit een rij genummerde gaatjes (1–10).
- De wachter geeft aanwijzingen: een **som** of een **raadsel** ("het aantal poten van een spin"). Het antwoord is het nummer van het gaatje waar de kabel in moet.
- De moeilijkheid groeit mee met de leeftijd die de ouder instelt (8 jaar: optellen tot 20; 12 jaar: vermenigvuldigen).
- **Fout insteken** is onschuldig en geeft direct een reactie (de kop flakkert). Het voelt als proberen, niet als falen.
- Een **gerepareerde kabel blijft zitten**. Zo zie je aan het apparaat hoe ver je bent. Dit vervangt de symboolringen.
- Per wachter één reparatie; elke kabel kan het symbool van zijn wachter dragen.

### Vier knoppen, vier wachters, en Elra
- **Elke knop is een wachter** (Firo, Wian, Ysa, Nera), met hun symbool erbij.
- **Elra heeft geen knop**: de vier wachters hebben haar vergeten, dus toen ze het apparaat maakten, gaven ze haar geen plek. Dat verklaart in het verhaal waarom er maar 4 knoppen zijn.
- Een knop van een wachter die nog slaapt doet niets, of laat de kop kort grijs flakkeren.
- Elra komt pas in beeld als alle vier wachters gewekt zijn. Dan roep je haar met een **code** op de knoppen 1–4, bijvoorbeeld **de volgorde waarin het kind de wachters heeft gewekt**. Die code staat nergens; het kind heeft hem zelf verdiend.
- De cijfers 1–4 kunnen later ook voor andere codes en raadsels gebruikt worden.

### De kop als baken en kompas
- De kop gloeit in de **kleur van de gekozen wachter** (bijvoorbeeld rood = vuur, Firo). Dit neemt de taak van de symboolringen over.
- Houdt de speler de communicator **rechtop**, dan wijst één vak de **richting** aan (de andere vakken blijven in de wachterkleur). Ook in de holster.
- Rechtop kijkt de camera naar de lucht; dat helpt de lichtmeting.

## Overwogen en afgewezen

De vier schetsen blijven bewaard als **backup**, met aanzichten, doorsneden en uitleg:
- online: https://claude.ai/artifact/7Z1pBJkV3VBo8EBGs6dtxT
- lokaal: `schetsen-vormen.html` in deze map.

| Optie | Waarom niet (als geheel) | Wat we wel overnamen |
| :--- | :--- | :--- |
| **A · Wachterlantaarn** (D-greep, kop in kooi, GPS-vin) | Het minst verrassend | De GPS-vin en het baken-idee |
| **B · Hoornpeiler** (zeskant, kelk, GPS-hoorn) | De hoorn is kwetsbaar; bovenin de greep wordt het smal | De versmalling (taille) |
| **C · Wortelzender** (organisch, buik, bloemknop) | Lastigst te printen, het minst "uitvinder" | — (mooi voor Elra; backup) |
| **D · Uitvinderskist** (koelribben, periscoop, kijkvenster) | Het minst Overzij-magisch | — |
| GPS op de rug | Kijkt in de hand naar de grond | — |
| Zeskantige kop met 6 oren ("fakkel") | 70–80 mm breed, zwaar van voren, haakt, 5 klepjes | Het idee van een vaste plek per wachter (symbool bij de kabel) |
| Achtkantige kop | Niet nodig: 8 vakken binnenin werken ook | — |
| Speaker in de achterdop | De speaker van 52 × 18 past daar niet | — |
| Losse kabels aan de buitenkant | Haken in de holster, kinderen trekken eraan | Het uiterlijk van een uitvinding |
| Eén reparatiekabel die je verplaatst | Je ziet je voortgang niet | — |
| Vorige / volgende / kiezen met de knoppen | Je verliest "één knop = één vriend" | — |
| Afvoergleuf in de camerakom | Niet nodig (besluit Sybolt) | — |

## Gevolgen voor het ontwerp
- **Herziet** `brainstorm/communicator/besluit.md` en `design-docs/communicator.md`:
  - de vorm (ronde staaf → E);
  - de draairing (→ 4 knoppen, één per wachter);
  - de symboolringen (→ kabels die blijven zitten en de kleur van de kop);
  - de lens (→ verdiepte camera);
  - het polskoord (→ vervalt).
- **Nieuw** in voortgang en beloning: repareren als manier van vrijspelen; de Elra-code.
- **Nieuw** quest-variant: een som of raadsel waarvan het antwoord een gaatje is.
- **Nieuw** de kompasfunctie van de kop.

## Gevolgen voor de hardware
Nieuwe eisen voor `.docs/hardware/hardware-eisen.md` (status `nieuw`):
1. **Reparatie-ingang:** een Dupont-header 1x10 in het aansluit-oor, met tot 5 kabels die tegelijk blijven zitten. Elke combinatie moet herkenbaar zijn op **één ADC-pin** (bijv. binair gekozen weerstanden). Alleen signaaldraden: een verkeerde verbinding moet onschuldig zijn.
2. **Kompasring:** de 8 leds van de kop tonen de richting als het apparaat rechtop staat (kompas met kantelcorrectie via de bewegingssensor).
3. **Lichtkamer met 8 vakken** en een dicht buisje rond de camera, zodat het ledlicht de camera (en de lichtmeting) niet stoort.
4. **Speaker 52 × 18** op zijn kant naast de FireBeetle, met gleufjes in de zijkanten van het knoppenpaneel.
5. **SHT41 in de taille**, tegenover de microfoon, in een eigen kamertje.
6. **Schroefdop** achterin met een vaste achterwand (USB-C, aan/uit, microSD).
7. **Koordoog vervalt.**

### Vragen voor de hardware-assistent (pastoets in Fusion)
- **Cameraflex:** haalt de flex van 75 mm het met de verdiepte camera (~63 mm nodig)?
- **Speaker:** hoe dik is hij, past hij op zijn kant naast het bord (~11 mm over), en waar komt de versterker?
- **SHT41:** is een eigen kamertje in de taille genoeg tegen de warmte van de FireBeetle (~15 mm)?
- **Kompas:** genoeg afstand tot de speakermagneet (~60 mm), de accu en de Dupont-pinnen?
- **GPS-oor boven de taille:** hoeveel lucht ziet de patch in de hand en in de holster, met de kop ervoor? Afstand tot de Dupont-pinnen in het onderste oor?
- **Stekkerrij:** welke weerstanden maken 5 kabels tegelijk herkenbaar op één ADC-pin? Past de header 1x10 met 5 korte kabels in het oor, met een doorvoer naar het chassis?
- **Schroefdop:** past een geprinte draad met O-ring om Ø40, met de vaste achterwand eronder?
- **Lichtkamer:** werkt een melkglasrand met 8 vakken en een opaak deksel (leds stralen naar voren, het licht moet naar de zijkant)?

## Input voor Claude Code
- **Afstemmen:** knop 1–4 = wachter 1–4. Alleen knoppen van gewekte wachters werken; een slapende wachter laat de kop kort grijs flakkeren.
- **Kopkleur:** de kop gloeit in de kleur van de gekozen wachter.
- **Kompasmodus:** rechtop toont één vak (één led) de richting; de rest blijft in de wachterkleur.
- **Repareren:** de firmware leest welke kabels in welke gaatjes zitten. Een reparatie telt als de kabel in het juiste gaatje zit; fout = kop flakkert. De juiste plek komt uit het hoofdstuk (som of raadsel, moeilijkheid naar leeftijd). Een gerepareerde functie wordt vrijgespeeld en blijft dat.
- **Elra-code:** na vier gewekte wachters opent een code op de knoppen 1–4 (standaard de volgorde waarin de wachters gewekt zijn) het contact met Elra.
- **Duimknop:** ongewijzigd (kort = rondje starten/stoppen; lang = praten na vrijspelen).

## Open vragen
- **Waar wijst het kompas naar?** Naar het noorden, of naar het questdoel ("de grote eik")? Naar het doel *vraagt een nieuwe meetmogelijkheid* (richting uit GPS + kompas).
- **Welke functie** hoort bij welke reparatie (bijvoorbeeld vuur = ledkleur, wind = microfoon)?
- **Hoe Elra wordt geroepen** in het slot: alleen de code, of ook iets met de lange druk op de duimknop?
- **Sommen en raadsels:** de lijst per leeftijd.
- **Materiaal** van de melkglasrand en de stootranden; de kleuren van wind en water (al open).
