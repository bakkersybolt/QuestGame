---
aangemaakt: 2026-11-14
bron: agent
prioriteit: laag
bestanden:
  - frontend/src/components/metrics/timeline/timelineOption.ts
  - frontend/src/components/metrics/timeline/timelineModel.ts
  - backend/app/schemas/metrics.py
---

# Drempellijnen in de tijdlijn uit de actieve instellingen

## Wat

De stippellijnen bij GPS-satellieten, wifi en de buiten-score (`REFERENCE` in `timelineModel.ts`) gebruiken vaste standaardwaarden. Na het opslaan van bijvoorbeeld wifi-grens −75 staat de lijn nog op −80.

## Waarom

Punt 3 uit "Nog open voor fase 3" van sprint 6b. De timeline-response bevat geen instellingen, dus het kon niet zonder schemawijziging en nieuwe fixtures; in fase 3 is het daarom blijven liggen.

## Aanpak

- Of `TimelineRead` krijgt een veld `thresholds` (`wifi_weak_dbm`, de GPS-grens, de buiten-scoregrens) uit `active_settings(db)`;
- of `MetricsView` haalt `GET /settings/game` op (dat doet de tab Instellingen al) en geeft de waarden door aan `buildTimelineOption`.
- Bij de eerste keuze: snapshot `tools/snapshots/metrics.json` en de fixture `timelineAfternoon` bijwerken.
