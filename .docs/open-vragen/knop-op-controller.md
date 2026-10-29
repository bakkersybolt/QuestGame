---
aangemaakt: 2026-10-24
bron: gebruiker
blokkeert: kan wachten
gerelateerd:
  - .docs/ontwerp/03-hardware-en-koppeling.md
  - .todos/firmware/hardware-onderdelen-kiezen.md
---

# Komt er een knop op de controller om een rondje zelf te starten en te stoppen?

## Context

In ronde 3 van de ontwerpsessie is besloten dat een rondje automatisch begint als de thuis-wifi wegvalt, en eindigt als de controller weer verbinding heeft. Reikt de wifi tot ver in de tuin, dan begint het rondje te laat of telt een stuk buiten niet mee. Een knop zou dat oplossen, maar het is nog niet bepaald of de hardware er een krijgt.

Tijdelijk gekozen: geen knop. Het rondje begint en eindigt alleen op de wifi-verbinding. Zie `.docs/ontwerp/03-hardware-en-koppeling.md`.

## Opties

1. **Een knop (aanbevolen)**: de speler start en stopt een rondje bewust, en dat maakt de meting betrouwbaarder. Kost één GPIO-pin en een gat in de behuizing, en het kind moet eraan denken.
2. **Geen knop, alleen de wifi**: geen extra handeling voor het kind, maar de grens van het rondje is zo goed als het wifi-bereik.
3. **Geen knop, wifi plus de buiten-score**: de backend knipt het rondje achteraf bij op de momenten dat de buiten-score omslaat. Geen extra hardware, wel meer rekenwerk in de backend.

## Besluit

Optie 1 (2026-10-26): er komt een duimknop om een rondje te starten en te stoppen; later ook ingedrukt houden om te praten. Zie `.docs/game-design/brainstorm/communicator/besluit.md`.

Hardware (2026-10-27): microswitch als duimknop op één GPIO-pin. Zie `.docs/hardware/brainstorm/hardware-stack/besluit.md` en `.docs/hardware/design-docs/componenten.md`.
