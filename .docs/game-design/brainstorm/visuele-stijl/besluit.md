---
aangemaakt: 2026-10-28
status: besloten
onderwerp: visuele stijl en de vijf wachters
schetsen:
  - https://claude.ai/artifact/BLei9ZyDhCF2HCV3L13D5L
  - .docs/game-design/brainstorm/visuele-stijl/stijlrichtingen-ronde-2.html
vastgelegd_in:
  - .docs/game-design/design-docs/GQ-stijlgids.md
---

# Visuele stijl: besluit

## Vraag
Hoe ziet QuestGame eruit? De kleuren en letters uit sprint 1 zijn gekozen voordat het verhaal vastlag. We zijn daarom blanco begonnen, vanuit het verhaal (Overzij, de Grauwte, de elementen en de wachters), met als richting "meer Ninjago en World of Warcraft".

## Besluit
- De stijl is **B · Runen van Overzij**: een oude, warme wereld van brons, steen, leer, perkament en runen (World of Warcraft), met heldere elementkleuren (Ninjago).
- De wachters zijn **kinderen van Overzij**: gewone jonge mensen, stoer getekend, elk met een bronzen uitvindersding op het hoofd (behalve Firo).
- Alle wachters houden de **communicator** (ontwerp E) vast op schaal, of dragen hem in de holster. De kop gloeit in hun kleur.
- **Elra** draagt geen uniform, geen brons en geen communicator, en heeft twee toestanden: vergeten (grijs, verdrietig) en gevonden (kleur, blij).
- De **elementkleuren** liggen vast, inclusief de twee die nog open waren: wind = lavendel `#B98CEA`, water = waterblauw `#2F86DA`.
- Alles staat in [`../../design-docs/GQ-stijlgids.md`](../../design-docs/GQ-stijlgids.md).

## Kaders
- **Wel:** warm donkerbruin in plaats van zwart; brons en perkament als basis; gloed alleen voor magie; de Grauwte als echt grijs; alleen vooraanzicht van personages.
- **Niet:** figuren, namen of logo's uit Ninjago of World of Warcraft; wapens; felle lichtbundels; eng of grimmig.

## Uitwerking voor gameplay en verhaal
- Hoe verder de speler komt, hoe kleuriger het spel wordt: een slapende wachter is grijs, een gewekte wachter heeft kleur.
- De speler herkent de communicator meteen in het spel: de wachters houden hem vast zoals het kind buiten.
- De vergeten Elra is grijs en verdrietig, met een dof zaadje. Als de speler helpt, krijgt Elra kleur en gaat het zaadje gloeien.

### De vijf wachters

| Wachter | Uiterlijk en kenmerk |
| :--- | :--- |
| Wian (wind) | Bruine huid, donkerbruin windhaar, grote bronzen uitvindersbril, lavendel cape met kraag, windhoorn |
| Ysa (ijs) | Lichte huid met sproeten, witblonde vlecht, bronzen haarband met ijskristal, ijsblauwe cape met bontrand |
| Nera (water) | Donkere huid, hoge zwarte knot met bronzen ring en zoeklicht, waterblauwe cape met druppelrand |
| Firo (vuur) | Olijfkleurige huid, rood stekelhaar, vuurrode cape met vlammetjesrand |
| Elra (natuur) | Warme huid, mosgroen haar met blaadjes en takje, groene ogen, mantel van bladeren, gloeiend zaadje |

Personagebladen (poses, emoties, kleurcodes) staan als HTML in deze map en online (links in de stijlgids).

## Overwogen en afgewezen
| Optie | Waarom niet |
| :--- | :--- |
| Ronde 1: drie tekenstijlen binnen de sprint-1-kleuren | De sprint-1-kleuren zijn gekozen zonder het verhaal; blanco begonnen |
| A · Elementenstrijders (meer Ninjago) | Te veel actie, te weinig sfeer van een oude wereld |
| C · Grauwte en gloed | Het idee van de grijze wereld is overgenomen; als hele stijl te grijs om mee te beginnen |
| Wachters als eigen volk (puntige oren) | Kinderen leven zich beter in bij "net als ik" |
| Wachters als kind van het element (windslierten) | Meer tekenwerk; minder herkenbaar |
| Staf in de hand | Vervangen door de communicator, zodat de speler het apparaat herkent |
| Zijaanzicht | Niet nodig; alleen vooraanzicht |
| Ysa met loep, Nera met druppel, Firo met zweetband | Vervangen door kristalband, zoeklicht en alleen stekelhaar |

## Gevolgen voor het ontwerp
- **Herziet** de kleuren en letters in `.docs/ontwerp/07-navigatie-en-uitstraling.md` (nacht-rood-goud, Cinzel en Nunito). De nieuwe basis is warm donkerbruin, brons en perkament, met Cinzel Decorative voor koppen. Nunito blijft voor tekst.
- **Elementkleuren** voor wind en water liggen nu vast (waren open in `design-docs/elementen.md`).
- De schermen (#2 Avontuur, #3 Verhaal, #4 Hoofdstuk) moeten opnieuw ontworpen worden in deze stijl.

## Gevolgen voor de hardware
- Geen nieuwe eisen. De ledkleuren van de kop volgen de elementkleuren uit de stijlgids.

## Input voor Claude Code
- Vervang de tokens uit sprint 1 door de tokens in `GQ-stijlgids.md` (basis- en elementkleuren, letters, vormen).
- Gebruik voor de wachters de personagebladen als bron (alleen vooraanzicht, vaste poses en emoties).
- Toon slapende of vergeten personages en onderdelen in grijstinten; gewekt = in kleur.

## Open vragen
- Hoe de schermen er in deze stijl uitzien (volgende stap: Avontuur-scherm).
- Een licht thema: is dat nog nodig, nu de stijl warm-donker is?
- Iconenset en badges in deze stijl.
