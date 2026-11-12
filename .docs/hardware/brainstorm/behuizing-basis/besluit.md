---
aangemaakt: 2026-10-27
status: besloten
onderwerp: basisindeling van de behuizing
eisen: [HW-03, HW-04, HW-05, HW-06, HW-07, HW-08, HW-09, HW-10, HW-11, HW-12, HW-14, HW-15]
vastgelegd_in:
  - .docs/hardware/design-docs/behuizing.md
  - .docs/hardware/design-docs/componenten.md
  - .docs/hardware/design-docs/stuklijst.md
  - .docs/hardware/design-docs/bekabeling.md
---

# Basisindeling van de behuizing: besluit

## Vraag
Hoe is de communicator van punt tot achterkant opgebouwd, zodat alle onderdelen uit de testset passen in een koker van ~20 × 4 cm, de sensoren op een goede plek zitten en het ding stevig genoeg is voor een kind van 8? En welke onderdelen vallen af nu we de echte maten kennen?

Uitgangspunt is de schets **C · Expeditiemodel** (https://claude.ai/artifact/W28oT63YPRQNW99ERdQ4Ws). Die schets is gemaakt voordat de maten van de onderdelen bekend waren. Hij geeft de **richting** (stevige staaf, gloeiende kop in een kooi van beugels, zwart met mosgroen), maar de maten worden opnieuw opgebouwd vanuit de onderdelen.

## Besluit

**Opbouw: zaklampgreep met een chassis in een dichte koker**
- Een dichte koker van **Ø40 mm buiten / Ø34 mm binnen**, zoals de greep van een zaklamp.
- Alle elektronica zit op een **chassis** dat van achteren in de koker schuift: FireBeetle en 18650 naast elkaar. Kop en achterkant sluiten de koker af.
- In het eindapparaat wordt de 18650 een **vaste cel met soldeerlipjes** in plaats van de houder met veercontacten (minder los, korter).

**Indeling van punt tot achterkant**

| Zone | Wat | Afspraak |
| :--- | :--- | :--- |
| Punt van de kop | Camera door het gat van de led-ring | Achter een **helder, krasvast venster**. De camera is ook de lichtmeter (zie onder) |
| Kop | Led-ring SK6812 (8 leds) in een doorschijnende kap, **GPS-patch ~45° schuin naast de camera** | GPS **niet** achter de led-ring: die printplaat heeft koperlagen en dekt de antenne af. Schuin geeft in de holster (verticaal) én in de hand (horizontaal) half zicht op de lucht. **Nog buiten testen** (satellieten en SNR in beide houdingen) |
| Beugels om de kop | 3D-geprinte kooi | **Zonder metaal:** geen metalen beugels, geen metallic verf of filament met metaaldeeltjes (verstoort de GPS) |
| Ringzone | **Vaste band** met rooster: microfoon boven, speaker + versterker onder, kompas ertussen | Geen draairing meer, dus gaten in het rooster kunnen. Kompas **zo ver mogelijk van de speakermagneet**; nog uitwerken |
| Schacht, bovenkant | **Keypad 1x4** op een vlak plateau en de **duimknop** | Plateau ~22 mm breed; zie `open-vragen/draairing-of-keypad-communicator.md` |
| Schacht, binnen | Chassis met **FireBeetle + 18650**, batterijmeter, microSD | Bord en cel naast elkaar in Ø34 |
| Achterkant | **USB-C en microSD op het eindvlak**, aan/uit **verzonken** en **ventilatie voor de SHT41** in de zijkant van de dop, **koordoog** | microSD via een verlengkabeltje (testset) of later een slot op het eigen bord |

**Wat vervalt (2026-10-27, besluit Sybolt)**
- **Symboollampjes / symboolstrook (HW-09):** de vijf pixel-leds op de schacht vervallen. Hoe de speler ziet welke wachters gewekt zijn, is een open vraag voor de game-designer.
- **Licht/UV-sensor LTR390:** vervalt. De **camera** neemt het licht meten over via zijn automatische belichting (sluitertijd en versterking). Hoe dat in de software werkt, bekijken we later. Daarmee vervalt ook het UV-venster in de kop.
- **Draairing Modulino Knob (HW-10):** past niet in Ø34 (zie de open vraag); voor de testset vervangen door het keypad 1x4.

**Fusion:** het Fusion-design "Communicator behuizing v0" is een verkennende test, **geen basis** voor het verdere ontwerp.

## Kaders
- **Wel:** dichte koker met een chassis dat erin schuift; geprinte beugels zonder metaal; helder venster voor de camera; rooster in een vaste band; achterkant als enige plek voor laden, kaart en schakelaar.
- **Niet:** metaal rond de GPS-antenne; GPS-antenne achter de led-ring of onder de camera-flex; gaten in een draaiend deel; temp/vocht ingesloten bij chip, leds of batterij.

## Overwogen en afgewezen
| Optie | Waarom niet |
| :--- | :--- |
| GPS-patch plat achter de camera en de led-ring | De koperlagen van de led-ring dekken de antenne bijna helemaal af; camera-flex en -klok storen |
| GPS-patch plat in de punt (naar voren) | Ideaal in de holster, maar de camera zit al in de punt |
| GPS-patch langs de bovenkant van de schacht | Goed in de hand, slecht in de holster, waar het rondje gebeurt |
| Mic en speaker achter de draairing | In een draaiend deel kunnen geen gaten |
| LTR390 houden naast de camera | Extra onderdeel, UV-venster nodig in de kop; de camera kan zon/schaduw en binnen/buiten ook onderscheiden |
| Symboolstrook houden | Neemt de plek van het keypad op de schacht in; besluit Sybolt |
| Schets C met de maten zoals getekend | Getekend zonder onderdeelmaten; stootrand en draairing van 48–50 mm zijn breder dan Ø40 |

## Berekeningen

**Lengte-indeling (voorlopig, van punt naar achterkant)**

| Zone | Lengte (mm) |
| :--- | ---: |
| Punt + kop (venster, camera, led-ring, GPS-patch) | ~45 |
| Ringzone (mic, kompas, speaker, versterker) | ~30 |
| Schacht (keypad, duimknop; chassis met FireBeetle, microSD, 18650, batterijmeter) | ~110 |
| Achterkant (USB-C, microSD, aan/uit, SHT41, koordoog) | ~15 |
| **Totaal** | **~200** |

- **18650 naast het bord:** cel Ø18,4 en bord 25,4 mm breed passen naast elkaar in Ø34, met ~10 mm hoogte voor het bord (zie het hardware-stack-besluit).
- **Keypad:** ~69 × 20 mm (schatting, na levering meten) op een plateau van ~22 mm; past op de schacht van ~110 mm samen met de duimknop.

**Stroombudget (gemiddeld tijdens een rondje)**

| Onderdeel | mA |
| :--- | ---: |
| ESP32-S3 actief, wifi uit | ~45 |
| GPS | ~30–40 |
| IMU + kompas + vocht + batterijmeter | ~1 |
| Keypad (weerstandsladder) | ~0 |
| Leds (alleen de kop, ~20 %) | ~40 |
| Camera als lichtmeter (~1 s per 10 s aan, 60–100 mA) | ~6–10 |
| Mic, speaker, SD (kort gebruik) | ~15 |
| Verlies regelaar | ~15 |
| **Totaal** | **~160** |

Op ~3000 mAh bruikbaar: **~18 uur** (eis 1–2 uur). Ongeveer gelijk aan eerst: de symboolstrook en draairing (~15 mA) gaan eraf, de camera als lichtmeter (~8 mA) komt erbij.

**I2C-adressen:** 0x10 GPS · 0x1C kompas · 0x30 camera (SCCB) · 0x36 batterijmeter · 0x44 temp/vocht · 0x6A beweging. 0x53 (licht/UV) en 0x76 (draairing) zijn vrij. Geen botsingen.

**Pinnen FireBeetle:** keypad als weerstandsladder op **1 ADC-pin** → 12 van ~12 vrije pinnen in gebruik, geen reserve meer. Met 4 losse GPIO's past het niet; daarom de ladder.

## Gevolgen voor de game
- **Gewekte wachters zien:** zonder symboolstrook moet dat anders (bijvoorbeeld via de kop of de app). Open vraag voor de game-designer.
- **Afstemmen:** met het keypad druk je op knoppen in plaats van te draaien. Open vraag voor de game-designer.
- **Licht meten:** zon/schaduw blijft meetbaar, maar alleen in de richting waar de punt naar wijst. In de holster is dat de lucht; in de hand waar het kind op richt.
- **Buiten-score:** UV valt weg; licht (camera), satellieten, temperatuur/vocht tegenover het weer en wifi blijven.

## Input voor Claude Code
- **Camera als lichtmeter (PoC):** helderheid afleiden uit de automatische belichting (sluitertijd + versterking) van de OV2640. Kort aan (bijv. ~1 s per 10 s) en niet tegelijk met een GPS-meting. Geen foto's opslaan of versturen voor de lichtmeting.
- **Meting:** `uv_index` vervalt; `lux` wordt een helderheidswaarde uit de camera (relatief, niet geijkt). Herzien op 2026-11-07: `lux` en `uv_index` vervallen allebei; licht komt later als `brightness` (zie `ontwerp/03-hardware-en-koppeling.md`).
- **Keypad 1x4:** weerstandsladder op 1 ADC-pin; één knop tegelijk herkennen.
- **Leds:** één SK6812-ketting van 8 leds (alleen de kop).
- **Draairing:** de Modulino Knob (I2C 0x76) vervalt.

## Open vragen
- `open-vragen/draairing-of-keypad-communicator.md`: afstemmen met knoppen, en hoe de speler gewekte wachters ziet zonder symboolstrook.
- Buiten-score zonder UV: besloten op 2026-11-07 (sprint 6), zie `ontwerp/01-doel.md`.
- GPS-plaatsing: buiten testen met satellieten en SNR, in beide houdingen.
- Kompas ten opzichte van de speakermagneet in de ringzone.
- microSD aan de achterkant: welk verlengkabeltje voor de testset.
- Materiaal en model van het cameravenster.
