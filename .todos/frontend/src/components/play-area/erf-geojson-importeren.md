---
aangemaakt: 2026-10-25
bron: agent
prioriteit: laag
bestanden:
  - frontend/src/components/play-area/YardEditor.vue
  - backend/app/services/yard_features.py
---

# Erf-onderdelen importeren en exporteren als GeoJSON

## Wat

Een knop om `yard_features` te exporteren als GeoJSON in het `erf.geojson`-formaat uit de brainstorm
(`properties.kind`, `r`, `label`, `check`), en om zo'n bestand te importeren.

## Waarom

Dan is het erf in een ander programma (zoals QGIS of geojson.io) te bewerken, of te bewaren als reservekopie. In
sprint 2 bestaat het formaat alleen als testfixture (`backend/tests/fixtures/playfield/erf.geojson`). Die fixture is
van een Google-screenshot overgetrokken en mag niet als echte data in de app komen.

## Aanpak

De omzetting staat al in de testhelper `yard_features_from_fixture()` (`backend/tests/factories.py`); maak er een
service van. Bij importeren: een onbekend `kind` overslaan met een melding, en alles als `needs_check` binnenhalen.
