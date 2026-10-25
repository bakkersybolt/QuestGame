---
aangemaakt: 2026-10-25
bron: agent
prioriteit: laag
bestanden:
  - frontend/src/views/play-area/PlayAreaView.vue
  - frontend/src/components/play-area/BoundaryControls.vue
  - frontend/src/components/play-area/TargetEditDialog.vue
  - frontend/src/components/play-area/AddPlaceDialog.vue
---

# Shadcn `tabs`, `select` en `slider` installeren

## Wat

Installeer `tabs`, `select` en `slider` met `frontend/scripts/shadcn-add.sh` en vervang de tijdelijke oplossingen:
reka-ui `Tabs*` direct in `PlayAreaView.vue`, native range-inputs in `BoundaryControls.vue` en native `<select>` in
`TargetEditDialog.vue` en `AddPlaceDialog.vue`.

## Waarom

De frontendregels vragen shadcn-componenten voor stijl en toegankelijkheid. In sprint 2 waren ze niet geïnstalleerd.

## Aanpak

Niet in fase 3 van sprint 2 gedaan: de specs en de e2e-test sturen de native elementen aan (`setValue`, `fill`,
`mousedown` op de tabs). Pas die mee aan; een shadcn-`Select` is geen `<select>` meer.
