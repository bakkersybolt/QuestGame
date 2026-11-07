---
aangemaakt: 2026-10-27
bijgewerkt: 2026-11-07
bron: hardware-assistent, aangevuld door gebruiker
blokkeert: kan wachten
gerelateerd:
  - .docs/hardware/brainstorm/hardware-stack/besluit.md
  - .docs/hardware/design-docs/componenten.md
  - .docs/hardware/design-docs/aansluitschema.md
  - .docs/game-design/design-docs/communicator.md
  - .docs/ontwerp/02-gebruikers-en-stromen.md
  - .docs/ontwerp/03-hardware-en-koppeling.md
  - firmware/src/pins.h
  - firmware/src/inputs.cpp
  - firmware/src/boot_guard.cpp
---

# Wordt de duimknop de aan/uit-knop (deep sleep, wakker te maken vanuit de software), en hoe past dat in het verhaal?

## Context

**Nu (2026-10-27):** de communicator krijgt een fysieke aan/uit-schakelaar (verzonken schuifje bij het USB-C-klepje, in de batterijdraad: `componenten.md`, `aansluitschema.md` §3). Zonder schakelaar loopt de batterij in de kast leeg, omdat het apparaat continu meet. Laden werkt alleen als de schakelaar aan staat (testopstelling). Het verhaal mag hiervoor iets veranderen.

**Voorstel gebruiker (2026-11-07):** geen fysieke schakelaar. De duimknop wordt ook de aan/uit-knop: uitzetten zet alles in deep sleep. En de backend moet het apparaat weer wakker kunnen maken.

### Wat kan

- **Uitzetten met de knop:** 3 s ingedrukt houden. Stem en ring melden het, het log wordt afgesloten (en gesynchroniseerd als er wifi is), daarna deep sleep. Een korte druk blijft het rondje starten en stoppen.
- **Aanzetten met de knop:** de duimknop zit op GPIO 3, een RTC-pin, dus `ext0`-wakeup werkt. Na het wakker worden controleert de firmware of de knop ~1,5 s ingedrukt blijft; zo niet, dan slaapt hij verder. Dat voorkomt per ongeluk aangaan in zak of holster.

### Wat de hardware nu tegenhoudt

Alle modules hangen vast aan 3V3 en VBAT (`aansluitschema.md` §3). In deep sleep van de ESP32 blijven ze stroom trekken. Schatting, niet gemeten:

| Module | Stroom tijdens slaap |
| :--- | :--- |
| GPS L76K (+ chipje van het Gravity-bordje) | ~30–40 mA |
| Led-ring, 8× SK6812, ook "uit" | ~4–8 mA |
| Versterker MAX98357 (SD-pin niet aangesloten) | ~2 mA |
| microSD, microfoon, IMU, rest | ~1–2 mA |
| **Totaal** | **~40–50 mA: 3500 mAh leeg in ~3 dagen** |

Nodig: een **stroomschakelaar die de ESP32 bedient**: een P-MOSFET of load-switch-IC in de VBAT-rail (ring + versterker) en een in de 3V3-rail naar de modules, aangestuurd door de vrije GPIO 38, met een weerstand die de schakelaar **standaard uit** houdt (een zwevende pin in deep sleep = alles uit). Verwacht slaapverbruik daarna ~0,1–0,5 mA, vooral regelaar en lader van de FireBeetle (nog meten). Het eigen controllerbord (`componenten.md`, "Nog open") moet dit hoe dan ook krijgen.

### Wakker maken vanuit de software

In deep sleep staat de wifi uit; een bericht komt niet aan. Mogelijk is een **wekker**: om de N minuten kort wakker, verbinden, een bewaard (retained) `wake`-bericht controleren, anders weer slapen. Bij ~3 s × ~120 mA per 10 min ≈ 0,6 mA gemiddeld. Reactietijd tot N minuten, alleen binnen bereik van de thuis-wifi. Te beperken tot speeluren (de RTC loopt door in deep sleep; tijd via NTP voor het slapen). Direct reageren kan alleen in light sleep met wifi aan; dan is hij niet echt uit (batterij in een dag of twee leeg).

### Vangnetten zonder schakelaar

- **Batterij < 5 %:** deep sleep zonder wekker, zodat de cel niet leegloopt. De PCM van de XTAR is het laatste vangnet.
- **Firmware hangt:** zonder schakelaar of bereikbare resetknop kan niemand hem herstarten. De hardware-watchdog moet altijd aan. `boot_guard` kent deep-sleep-wakeup al als opstartreden (`RESET_DEEP_SLEEP`).
- **Laden:** zonder schakelaar laadt hij altijd als USB erin zit, ook in slaap.

### Wat er verandert bij optie 1

- **Hardware:** twee stroomschakelaars, GPIO 38 in gebruik, schuifschakelaar vervalt: `componenten.md`, `aansluitschema.md`, `pins.h`, `behuizing.md` (geen verzonken schuifje).
- **Koppeling** (skill `device-koppeling`): commando `sleep`, bewaard `wake`-bericht, status "slaapt" naast "offline"; contract, backend, firmware, simulator en frontend tegelijk.
- **Ontwerp:** `03-hardware-en-koppeling.md` ("knop: nog geen functie", voeding) en `02-gebruikers-en-stromen.md` stap 1 ("aan/uit-knop onder de schroefdop").

Tijdelijk gekozen: de testset houdt de schuifschakelaar tot er besloten is (`aansluitschema.md` §3).

## Opties

### A. Aan/uit

1. **Duimknop als aan/uit, met stroomschakelaars en wekker (aanbevolen):** geen schakelaar in de behuizing, de backend kan hem wekken, maanden stand-by. Kost twee schakelaars, een GPIO en een flinke plak firmware en koppeling.
2. **Duimknop als aan/uit, met stroomschakelaars, zonder wekker:** zelfde hardware, eenvoudiger firmware; alleen het kind zet hem aan.
3. **Schuifschakelaar houden (huidige stand):** geen extra hardware; de backend kan hem nooit wekken; laden alleen met schakelaar aan.

### B. Interval van de wekker (alleen bij A1)

1. **Elke 10 minuten, alleen tussen 7 en 20 uur (aanbevolen):** ~0,6 mA overdag, 's nachts niets; reageren binnen 10 minuten.
2. **Elke 2 minuten:** sneller (~3 mA gemiddeld, dan ~6 weken stand-by in plaats van maanden).
3. **Elk uur:** zuinig, maar wekken op afstand voelt traag.

### C. Verhaal

1. **"Wekken en laten rusten" (aanbevolen bij A1):** knop ingedrukt houden = de communicator wekken (de kop gloeit op), weer ingedrukt houden = laten rusten. Wekt de backend hem, dan "roept Wian hem wakker". Sluit aan bij "de communicator moet rusten" bij het laden.
2. **Onzichtbaar in het verhaal:** gewoon aanzetten, zoals een zaklamp.
3. **Automatisch aan bij oppakken:** de IMU wekt de ESP32 bij beweging (wake-on-motion op een interruptpin). Vraagt meer van de firmware en kost een extra RTC-pin; kan later bovenop A1.

## Besluit

_Nog open. A en B: gebruiker. C: game-designer._
