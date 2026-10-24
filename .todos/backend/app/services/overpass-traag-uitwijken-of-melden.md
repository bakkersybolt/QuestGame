---
aangemaakt: 2026-10-24
bron: agent
prioriteit: middel
bestanden:
  - backend/app/services/osm_places.py
  - frontend/src/views/play-area/PlayAreaView.vue
---

# Een trage Overpass opvangen: uitwijkserver of duidelijke wachttijd

## Wat

Kies hoe de app omgaat met een drukke Overpass-server. Mogelijkheden: een tweede Overpass-instantie als uitwijk
(`OVERPASS_URL` als lijst), of in #5 tijdens het ophalen laten zien dat het tot een minuut kan duren.

## Waarom

In fase 3 van sprint 1 deed `overpass-api.de` er 33-37 s over voor een veld van ongeveer 200 x 150 m, en 24 s voor
een triviale query. Ook `/api/status` gaf een time-out. De time-out is nu 60 s in de backend en 75 s in de
frontend (commit "fix(play-area): wait long enough…"). Bij nog meer drukte geeft ophalen een 502. De knop toont nu
alleen "Plekken ophalen…", zonder te zeggen dat het lang kan duren.

## Aanpak

Eerst meten hoe vaak het misgaat in productie (log van `Overpass request failed`). Bij een uitwijkserver: houd
je aan de gebruiksregels van die instantie.
