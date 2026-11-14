---
aangemaakt: 2026-11-14
bron: agent
prioriteit: middel
bestanden:
  - backend/app/services/sensor_minutes.py
  - backend/app/services/log_sync.py
---

# Weer ophalen buiten de open transactie

## Wat

`sensor_minutes.update_for_chunk` haalt het weer bij Open-Meteo op terwijl de databasetransactie van `log_sync.store_chunk` open staat. Bij een trage Open-Meteo blijft die transactie tot ongeveer 10 s open.

## Waarom

Punt 6 uit "Nog open voor fase 3" van sprint 6b. Een lange transactie houdt locks en een verbinding uit de pool vast terwijl er stukken van de log binnenkomen.

## Aanpak

- Haal het weer op vóór de transactie (of cache het per uur, zoals `services/weather` al per dag doet), en geef het mee aan `update_for_chunk`;
- of reken de minuten in een aparte taak na de commit uit. Test met een trage nep-Open-Meteo dat de chunk-ack niet wacht.
