---
bijgewerkt: 2026-10-27
bron: hardware-assistent
status: open
eisen: [HW-03, HW-05, HW-06, HW-07, HW-08, HW-11, HW-12, HW-14, HW-15]
besluiten:
  - .docs/hardware/brainstorm/behuizing-basis/besluit.md
  - .docs/hardware/brainstorm/hardware-stack/besluit.md
open_vraag: .docs/open-vragen/nieuwe-vorm-communicator.md
---

# Ontwerpbrief: vorm van de communicator

## Samenvatting
Vraag aan de game-design-assistent: maak **3–4 nieuwe ontwerpen** voor de vorm van de communicator. Ze moeten passen bij de echte onderdelen en mogen **speelser** zijn dan een strakke ronde staaf: met uitsteeksels, wisselende doorsneden en een kop die groter mag zijn dan de greep. Het blijft een **vondst uit Overzij**. Schets C (Expeditiemodel) is de richting, maar die werd te veel "buitensportgerei". Speelsere vormen mogen meer magie en natuur van Overzij uitstralen.

Daarna toetst de hardware-assistent elk ontwerp in Fusion op pasvorm.

## Wat vastligt (hardware)

| Zone (van achter naar voor) | Lengte | Wat erin moet | Minimale binnenruimte |
| :--- | ---: | :--- | :--- |
| Achterkant | ~20 mm | USB-C-bus, microSD-sleuf, aan/uit verzonken, ventilatie temp/vocht (SHT41), koordoog | ~28 × 22 mm |
| Greep/schacht | ~100 mm | 18650-cel (Ø 18,4 × 69) met daarboven de FireBeetle (60 × 25,4), GPS-bordje (37 × 27 × 8), duimknop, keypad 1x4 (**plat vlak** van ~69 × 20) | ~31 × 31 mm (cel en bord gestapeld) |
| Ringzone | ~30 mm | speaker Ø 28 × 5, batterijmeter 26 × 20, versterker 18 × 18, microfoon 20 × 20; **rooster** voor mic en speaker | ~30 × 30 mm |
| Kop | ~45 mm | led-ring Ø 32 die **rondom** gloeit, camera in de punt achter een helder venster, kompas 26 × 20 × 5, **GPS-patch schuin onder 45°** | Ø ~34 mm + plek voor de antenne |

- **Lengte:** ~200 mm, **±15 mm** mag.
- **Greep:** bij voorkeur Ø 36–42 mm of ovaal (~34 × 30 mm binnen), zodat een kinderhand van 8–12 jaar hem goed vasthoudt. Dikker mag waar het nodig is (bijvoorbeeld een buik bij cel en bord), maar geef dat aan.
- **Vervallen:** de draairing, de symboollampjes en de UV-sensor. De ringzone is een **vaste band**, er draait niets.

## Eisen
- **Dragen:** in de hand en in een holster aan de riem, **kop omhoog**. In de holster moeten de kop en de GPS-antenne vrij zicht hebben.
- **Camera:** in de punt, kijkt waar de kop naar wijst, door het gat van de led-ring. De camera is ook de lichtmeter.
- **Cameraflex is maar 75 mm:** geen lange "hals" tussen kop en greep. De kop moet dicht bij het hoofdbord (FireBeetle) zitten.
- **GPS-antenne:**
  - **onder 45° aan de zijkant van de kop**; hij mag onder de led-ring uitsteken;
  - kijkt schuin omhoog, zodat hij zowel in de holster (verticaal) als in de hand (horizontaal) werkt;
  - de maat is een schatting (~25 × 25 × 4–8 mm), nog meten;
  - **niet** achter de printplaat van de led-ring, de accu of metaal. Geen metaal eromheen, ook geen metallic verf.
- **Kompas:** **≥ 30 mm** van de speakermagneet en **≥ 50 mm** van de accu. Desnoods in een eigen uitsteeksel.
- **Bediening:**
  - keypad 1x4 op een **vlak stuk** van ~70 × 22 mm;
  - de duimknop is **met de duim te vinden zonder te kijken**.
- **Geluid:** rooster bij microfoon en speaker. Microfoon en speaker niet direct naast elkaar.
- **Temp/vocht (SHT41):** ventilatie **niet** op een plek die de hand of de holster inpakt. De temperatuurmeting mag niet beïnvloed worden door de warmte van de hand, de chip of de accu.
- **Achterkant:**
  - USB-C, microSD en aan/uit zijn bereikbaar, maar het batterijvak gaat alleen met gereedschap open;
  - de achterdop **mag groter of anders gevormd zijn**, want daar moet veel in.
- **Uitsteeksels:** stevig, niet om af te breken. Ze mogen niet blijven haken bij het uit de holster trekken.
- **Opbouw:** een chassis met alle elektronica schuift in de buitenkant. Kop en achterkant schroef je aan het chassis vast (inserts M1,6 tot M3).
- **Printen:**
  - 3D-printbaar op de Elegoo Neptune 4 Pro (max 225 × 225 × 265 mm);
  - testprints in PLA, het eindmateriaal kiezen we later;
  - overhang **≤ 45°**, weinig support;
  - wanden **≥ 1,6 mm** (liefst 2–3 mm);
  - buitenranden afgerond (**≥ 0,5 mm**).
- **Kinderen 8–12:** geen scherpe randen, geen losse kleine onderdelen, moet een val kunnen hebben, bestand tegen spatwater.

## Problemen met de ronde staaf van Ø 40 (uit de test in Fusion)
- **Alles krap:** de bovenkant van de FireBeetle zit 0,1 mm van de wand, het GPS-bordje 0,4 mm, de batterijmeter 0,6 mm.
- **GPS-patch past niet** in een ronde kop van Ø 34 naast de camera.
- **Keypad:** een plat keypad op een ronde koker vraagt een extra plateau.
- **Ringzone:** wordt een dunne ring van ~2,4 mm wand, dus zwak.
- **Weinig speling** voor kabels, stekkers en de cameraflex (75 mm, krap).

## Kansen voor een speelsere vorm
- Een **"oor" of vin onder 45°** aan de kop als behuizing voor de GPS-antenne. Dat kan ook een herkenbaar Overzij-detail worden.
- Een **platte rug** waar het keypad ligt (bijvoorbeeld een D-vorm of een zeskant in plaats van rond). Dat helpt ook tegen wegrollen.
- Een **dikkere buik** bij de cel en de FireBeetle, en een slankere greep elders.
- **Kieuwen of ribben** als rooster en ventilatie.
- Een **kop die groter is** dan de greep, met beugels als stootrand.
- Een uitsteeksel voor het kompas, ver van speaker en accu.
- Uitsteeksels die in de holster vallen en ervoor zorgen dat hij er niet uitglijdt.

## Wat terug moet per ontwerp
- Een **zijaanzicht, vooraanzicht en bovenaanzicht**, met de zones en de geschatte maten.
- Een doorsnede van de greep en van de kop.
- Waar de GPS-antenne, het kompas, het keypad, de duimknop, het rooster, de ventilatie en de achterkant zitten.
- **Hoe hij opengaat:** uit welke delen hij bestaat en waar de naden lopen.
- Waarom het past bij het verhaal en bij Overzij.

## Vervolg
De hardware-assistent toetst elk ontwerp in Fusion op pasvorm, met hetzelfde chassis en dezelfde plaatshouders als in "Communicator chassis v1". Daarna kiest Sybolt een ontwerp.

## Nog open
- De echte maten van de onderdelen (na levering meten): GPS-patch, speaker, microfoon, kompasbordje, componenthoogte FireBeetle.
- Of de cameraflex van 75 mm volstaat (anders een andere camera).
