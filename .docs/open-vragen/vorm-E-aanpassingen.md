---
aangemaakt: 2026-10-27
bron: hardware-assistent
status: open
blokkeert: kan wachten
gerelateerd:
  - .docs/game-design/brainstorm/communicator-vorm/besluit.md
  - .docs/hardware/design-docs/ontwerpbrief-vorm.md
---

# Ontwerp E (Wachtersbaken): vier aanpassingen om alles te laten passen

## Context

De hardware-assistent heeft ontwerp E in Fusion getoetst, met de echte 3D-modellen van de FireBeetle, het kompasbordje, de batterijmeter en de temperatuursensor. Zie het besluit in `.docs/game-design/brainstorm/communicator-vorm/besluit.md` en de ontwerpbrief in `.docs/hardware/design-docs/ontwerpbrief-vorm.md`.

E werkt goed: in de greep is ruim plek, de FireBeetle past met 2–3 mm lucht en het kompas zit ver genoeg van speaker en accu. Om **alles** te laten passen zijn vier aanpassingen nodig. Sybolt is akkoord met deze aanbeveling (2026-10-27); de vorm blijft aan de game-designer.

## De vier aanpassingen

1. **Taille Ø40 en 41 mm lang** (was Ø36 × 36). Totale lengte ~210 mm (binnen de 200 ± 15).
   - Het GPS-bordje (L76K, **32 × 37 × 8**, volgens DFRobot; eerder gedacht 27 × 37) staat dan rechtop in het midden van de taille, met het kompas erachter in de kop. In Fusion: 1,0 mm lucht tot de wand.
   - Bij Ø38 raakt het bordje de wand net (0 mm); Ø40 is daarom gekozen.
   - De microfoon en de temp/vochtsensor krijgen ruimte (sensor 2,5 mm; microfoon ~0,3 mm, door hem 1 mm naar binnen te zetten ~1,3 mm).
2. **GPS-oor 31 mm breed** (was 28), zodat een GPS-patch van 25 mm past (0,5 mm per kant).
3. **Aansluit-oor 7 mm dieper**, of **haakse pinnen**. In een oor met een schuine (45°) voorkant is alleen het achterste deel diep. Een rij van 10 Dupont-stekkers past met de pinnen opzij (0,25 mm over), maar dan is er weinig ruimte om de kabels te buigen.
4. **Camera met een flex van 150 mm** (hardware, geen gevolg voor de vorm). De camera-aansluiting zit midden op de FireBeetle; de route naar de camera is ~100–110 mm. 75 en 100 mm zijn te kort. Nog controleren op het echte bord.

**Afgeraden:** het GPS-bordje plat in een breder GPS-oor. Het oor zou dan ~38 mm breed en ~8 mm langer moeten worden, en de patch komt vlak op het bordje te liggen (meer storing).

## Gevolg voor de vorm

Met een taille van Ø40 is de taille bijna even breed als de greep (42 × 38). Het **taille-effect wordt kleiner**. Ideeën om het terug te brengen, ter keuze van de game-designer:
- ribben of kieuwen in de taille, zodat hij smaller oogt;
- een dunnere kraag of groef tussen greep en taille;
- de kop iets groter, zodat het contrast blijft.

## Vraag aan de game-designer

Past dit in ontwerp E, of stel je een andere oplossing voor die dezelfde ruimte geeft? De hardware-assistent toetst een nieuwe versie weer in Fusion.

## Besluit

_Nog open._
