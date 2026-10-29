---
bijgewerkt: 2026-10-28
besluiten:
  - .docs/game-design/brainstorm/visuele-stijl/besluit.md
---

# GQ-stijlgids

Versie: 1.0, vastgesteld op 2026-10-28
Gekozen richting: **B · Runen van Overzij** (meer World of Warcraft, met de elementkleuren van Ninjago)
Gevoel in één zin: een oude, warme wereld van brons, steen, leer en perkament, die grijs begint en kleur terugkrijgt.

> Deze gids vervangt de kleuren en letters uit sprint 1 (`.docs/ontwerp/07-navigatie-en-uitstraling.md`). Die zijn gekozen voordat het verhaal vastlag. Zie "Gevolgen" in het besluit.

## Samenvatting

- Overzij is een **oude fantasywereld** met brons, steen, leer, perkament en runen.
- De wachters zijn **kinderen van Overzij**: gewone jonge mensen, stoer getekend (groot hoofd, grote handen), met een bronzen uitvindersding op het hoofd.
- Elk element heeft een **vaste kleur**. Die kleur zit in de cape van de wachter en in de gloed van de communicator.
- De **Grauwte** is in beeld letterlijk grijs: wie slaapt of vergeten is, is grijs; wie gewekt is, heeft kleur.

## Kleuren (tokens)

### Basis (schermen)

| Token | Hex | Gebruik |
| :--- | :--- | :--- |
| `--gq-achtergrond` | `#1D140D` | Schermachtergrond (warm donkerbruin) |
| `--gq-vlak` | `#30241A` | Panelen en kaarten |
| `--gq-tekst` | `#F5EEE0` | Tekst op achtergrond en vlak |
| `--gq-tekst-zacht` | `#C3B5A3` | Bijschriften |
| `--gq-perkament` | `#EEE0C4` | Tekstballonnen, questkaarten, logboek |
| `--gq-perkament-tekst` | `#392316` | Tekst op perkament |
| `--gq-brons` | `#B48044` | Randen, ornamenten, beslag |
| `--gq-brons-licht` | `#E5B568` | Glans op brons |
| `--gq-brons-donker` | `#7C4A1C` | Schaduw op brons |
| `--gq-goud` | `#F4BF3F` | Koppen, beloning, "quest gehaald" |
| `--gq-primair` | `#A82418` | Hoofdknop (gelakt rood met bronzen rand) |
| `--gq-contour` | `#140B06` | Alle contouren (donkerbruin, nooit zwart) |
| `--gq-grauwte` | `#7F8083` | De Grauwte: alles wat (nog) grijs is |

Contrast gecontroleerd: tekst op achtergrond en vlak, perkament-tekst op perkament, wit op `--gq-primair` (circa 6,5 : 1) en goud op achtergrond halen allemaal minstens 4,5 : 1.

### Elementen

| Element | Wachter | Hoofdkleur | Licht | Donker |
| :--- | :--- | :--- | :--- | :--- |
| Wind (herfst) | Wian | `#B98CEA` lavendel | `#E4CBFF` | `#60438D` |
| IJs (winter) | Ysa | `#92DFF2` ijsblauw | `#E2F8FF` | `#3F7C9C` |
| Water (lente) | Nera | `#2F86DA` waterblauw | `#A9D4FF` | `#134C8C` |
| Vuur (zomer) | Firo | `#F4421D` vuurrood | `#FFC15A` | `#9E2410` |
| Natuur (de vijfde) | Elra | `#4FA65A` bladgroen | `#A6E39A` | `#2B6B3A` |

Goud (`#F4BF3F`) blijft voor beloning en is geen elementkleur.

## Letters

- **Koppen:** Cinzel Decorative, 700/900. 36 / 48 / 64 px. Alleen voor koppen en grote knoppen.
- **Tekst:** Nunito, 400/700/800. 24 / 28 px op tablet. Lopende tekst altijd in Nunito.
- **Knoppen:** Cinzel Decorative 900, minstens 24 px.

## Vormen

- **Hoekradius:** knoppen 10 px, panelen 14 px.
- **Contour:** donkerbruin `#140B06`. Personages 3 px op 240 px hoogte; UI-randen in brons, 3 px.
- **Beslag:** panelen krijgen een bronzen rand met een dunne donkere binnenrand. Klinknagels mogen als detail.
- **Schaduw:** knoppen hebben een harde donkere schaduw onder de knop (6 px), die bij indrukken kleiner wordt.
- **Verloop:** wel op brons, leer, capes en huid (zacht, van licht naar donker). Geen verloop achter tekst.
- **Gloed:** alleen voor magie: de kop van de communicator, het zaadje van Elra, gewekte kleur en beloningen.

## Componenten (eerste opzet, uit te werken bij de schermen)

- **Hoofdknop:** gelakt rood (`--gq-primair`) met bronzen rand, Cinzel Decorative, wit, minstens 100 px hoog op tablet. Indrukken: 3 px omlaag.
- **Tekstballon van een wachter:** perkament met bronzen rand en een staartje naar de wachter.
- **Questkaart:** perkament met een kopbalk in de kleur van het element en de titel in Cinzel Decorative.
- **Titel/rang:** pil in de kleur van het maatje, met bronzen rand.
- **Terug en menu:** linksboven en rechtsboven, op elk scherm op dezelfde plek.

## Iconen

- **Raster:** 64 × 64 px met 4 px marge.
- **Stijl:** gevuld, met de donkerbruine contour (3 px) en brons/perkament als basis. Element-iconen in hun elementkleur.
- Altijd met een woord erbij, behalve heel bekende (▶, ✕).

## Personages

- **Verhouding:** hoofd : lijf ongeveer 1 : 1,2. Groot hoofd, grote handen, korte benen.
- **Gezicht:** grote ronde ogen met één lichtpuntje rechtsboven, blosjes, kleine neus. Meisjes hebben wimpers. Altijd vriendelijk, nooit boos of eng.
- **Alleen vooraanzicht.**
- **Vaste poses:** met de communicator in de hand; rust (communicator in de holster); duim omhoog; juichen.
- **Vaste emoties:** blij, verrast, teleurgesteld (zacht), aanmoedigend, denkend. Elra heeft ook verdrietig.
- **Wachteruniform:** leren jerkin met bronzen knopen, bronzen schouderstukken, leren riem en laarzen, en een cape in de elementkleur met een seizoensrand om de kraag.
- **De communicator:** altijd op schaal, 20 cm lang en ongeveer 2,5 keer de vuist. In de hand wordt hij in het midden vastgehouden, met de kop omhoog. Anders zit hij in de holster rechts aan de riem, met kop en oren erboven. De kop gloeit in de kleur van de wachter die praat.

### Vaste personages

| Wachter | Kort | Herkenning | Personageblad |
| :--- | :--- | :--- | :--- |
| **Wian** (wind, herfst, jongen) | Maatje van de eerste speler | Grote bronzen uitvindersbril in donkerbruin windhaar; lavendel cape met kraag; windhoorn aan de riem | `brainstorm/visuele-stijl/wian-personageblad.html` · [online](https://claude.ai/artifact/8SeTW16pc1KsicbpdjjFqS) |
| **Ysa** (ijs, winter, meisje) | De rustige | Witblonde vlecht die achter het hoofd begint; bronzen haarband met gloeiend ijskristal; sproeten; witte bontrand | `brainstorm/visuele-stijl/ysa-personageblad.html` · [online](https://claude.ai/artifact/NzBkCfHUVbWx7xXyQGH9nA) |
| **Nera** (water, lente, meisje) | De reiziger | Hoge zwarte knot met bronzen ring en een klein zoeklicht dat waterblauw gloeit; druppelrand | `brainstorm/visuele-stijl/nera-personageblad.html` · [online](https://claude.ai/artifact/WxAy7Nt6SdNdfuxzKEqDhV) |
| **Firo** (vuur, zomer, jongen) | De renner | Rood stekelhaar als vlammen, als enige zonder bronzen ding op het hoofd; vlammetjesrand | `brainstorm/visuele-stijl/firo-personageblad.html` · [online](https://claude.ai/artifact/BvSvASJ5VrJW4cWQ4f4WnR) |
| **Elra** (natuur, de vijfde, jongen of meisje open) | De vergeten wachter | Geen uniform, geen brons, geen communicator; mantel van bladeren, mosgroen haar met blaadjes en takje, groene ogen, gloeiend zaadje. Twee toestanden: vergeten (grijs, verdrietig) en gevonden (kleur, blij) | `brainstorm/visuele-stijl/elra-personageblad.html` · [online](https://claude.ai/artifact/GK1gx4TYpGNmqV8fABzLmZ) |

Kleurcodes per personage staan op het personageblad.

## Schermen

- **Canvas:** 1180 × 820 px (tablet liggend), 40 px veilige rand.
- **Vaste plekken:** terug linksboven, rang/titel en menu rechtsboven, hoofdknop rechtsonder (binnen bereik van de duim).
- **Kindvriendelijk:** tikvlakken minstens 64 × 64 px met 24 px tussenruimte, tekst minstens 24 px, één hoofdactie per scherm, kleur nooit als enig signaal.

## De Grauwte

- Wat slaapt, vergeten of nog niet bevrijd is, is **grijs** (`--gq-grauwte` en grijstinten). Een slapende wachter is helemaal grijs; zijn uitvindersding is dof.
- Wat de speler bevrijdt, krijgt zijn **kleur terug**, eventueel met een korte gloed of gouden vonkjes.
- Gebruik grijs nooit om iets eng te maken: grijs is verdrietig en stil, niet dreigend.

## Niet doen

- Geen zwart als contour of achtergrond; altijd het warme donkerbruin.
- Geen figuren, namen of logo's uit Ninjago of World of Warcraft: inspiratie, geen kopie.
- Geen wapens; de wachters vechten nooit.
- Geen felle lichtbundels; licht is altijd een zachte gloed.
- Geen Cinzel Decorative voor lopende tekst.
- Elra nooit met brons, uniform of communicator.

## Wijzigingen

- 1.0 (2026-10-28): eerste versie. Stijl B gekozen; de vijf wachters vastgelegd; water = `#2F86DA`, wind = `#B98CEA`.
