---
aangemaakt: 2026-10-27
bron: hardware-assistent
blokkeert: kan wachten
gerelateerd:
  - .docs/hardware/brainstorm/behuizing-basis/besluit.md
  - .docs/hardware/design-docs/componenten.md
  - .docs/ontwerp/01-doel.md
  - .docs/ontwerp/03-hardware-en-koppeling.md
  - contract/messages.json
---

# Buiten-score zonder UV: hoe meten we licht met de camera?

## Context

Op 2026-10-27 heeft Sybolt besloten dat de licht/UV-sensor **LTR390 vervalt**. De **camera (OV2640)** neemt het licht meten over. Hoe dat in de software werkt, bekijken we later.

Op deze plekken staat nog licht/UV of de LTR390:
- `ontwerp/01-doel.md`: de buiten-score gebruikt "licht/UV".
- `ontwerp/03-hardware-en-koppeling.md`: hardware-stack (LTR390 of BH1750) en de meting `lux`, `uv_index` elke 10 s.
- `contract/messages.json`: de velden `lux` en `uv_index`.
- `sprints/overzicht.md`: noemt de LTR390.

Wat de hardware levert:
- De OV2640 regelt zijn belichting zelf (sluitertijd en versterking). Daaruit volgt een **helderheidswaarde**: relatief, niet geijkt in lux. Zon tegenover schaduw (~10×) en buiten tegenover binnen (>100×) zijn goed te onderscheiden.
- De camera meet alleen **in de richting van de punt**. In de holster wijst die naar de lucht.
- De camera gebruikt ~60–100 mA als hij aan staat. Daarom kort meten (bijv. ~1 s per 10 s) en niet tegelijk met een GPS-meting.
- **UV** is er niet meer.
- De camera (HW-12) is nu ook in de PoC nodig, als lichtmeter. Foto's blijven voor later.

## Opties

1. **`lux` wordt helderheid uit de camera, `uv_index` vervalt:** de buiten-score gebruikt licht (camera), satellieten, temperatuur/vocht tegenover het weer, en wifi.
2. **Helderheid als nieuwe meting met een eigen naam** (bijv. `brightness`), zodat niemand denkt dat het geijkte lux is; `lux` en `uv_index` vervallen.
3. **Lichtmeting uit de buiten-score halen** en alleen gebruiken voor zon/schaduw-quests.

## Besluit

_Nog open. Voor Claude Code: kies hoe de meting heet en hoe de buiten-score wordt opgebouwd, en werk ontwerp/01, ontwerp/03, het contract, de firmware en de simulator samen bij (skill `device-koppeling`)._
