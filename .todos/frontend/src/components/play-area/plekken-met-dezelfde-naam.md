---
aangemaakt: 2026-10-24
bron: agent
prioriteit: laag
bestanden:
  - frontend/src/components/play-area/PlaceList.vue
  - backend/app/services/osm_places.py
---

# Plekken met dezelfde naam uit elkaar houden

## Wat

Maak plekken met dezelfde naam herkenbaar, in de lijst en in het verhaal. Bijvoorbeeld: nummer naamloze
OSM-plekken van dezelfde soort ("Bankje 1", "Bankje 2"), of markeer de plek op de kaart als je over de rij gaat.

## Waarom

Bij het echte ophalen rond het Domplein (fase 3, sprint 1) kwamen twee naamloze bankjes binnen. Beide heten
"Bankje", hun markers op de kaart overlappen, en in de lijst zijn de rijen gelijk. De beheerder weet niet welke
hij uitzet. Later noemt het AI-verhaal ze ook allebei "Bankje".
