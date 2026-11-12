---
aangemaakt: 2026-11-07
bron: agent
prioriteit: laag
bestanden:
  - backend/app/services/outings.py
  - frontend/src/views/outings/OutingView.vue
  - frontend/src/views/outings/OutingsView.vue
---

# Een vervallen `receiving`-rondje melden aan #6, #7 en #2

## Wat

`update_outings` in `backend/app/services/outings.py` verwijdert een rondje met status `receiving` waarvan de
minuten bij een nieuwe berekening niet meer buiten zijn ("Rondje %s vervalt: geen buitenminuten meer"). Dat gebeurt
stil: er gaat geen event `{"type":"outing",…}` over `/devices/stream` en geen `notify_console`.

## Waarom

#7 van dat rondje blijft dan "Stukken komen binnen" tonen tot de beheerder herlaadt (dan 404), #6 houdt de rij tot de
volgende herlaadbeurt, en #2 kan "Log komt binnen…" blijven tonen tot het volgende seintje. Gevonden in sprint 6,
fase 2 (punt 8 van "Nog open").

## Aanpak

Na het verwijderen een event met een nieuwe status (bijv. `"removed"`) publiceren en `notify_console(player_id)`
aanroepen; #7 toont dan "Dit rondje bestaat niet meer." met "Terug naar Rondjes", #6 herlaadt de eerste pagina.
`OUTING_STATUSES` in `useDeviceStream.ts` en het type `OutingEvent` moeten die status dan kennen.
