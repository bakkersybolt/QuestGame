---
aangemaakt: 2026-11-07
bron: agent
prioriteit: laag
bestanden:
  - tools/sim_scenarios.py
---

# Stappen van een simulatorscenario na elkaar in de tijd zetten

## Wat

`tools/sim_scenarios.py` verschuift elke stap zo dat het log eindigt op het moment dat de stap begint. Twee stappen
kort na elkaar (`first_contact_series`, of `--step 1` en daarna `--step 2`) krijgen daardoor sessies die elkaar in
de tijd overlappen. In de API-snapshot van fase 3 (sprint 6) liep rondje 1 van 21:37 tot 21:47 en rondje 2 (een
andere sessie) van 21:44 tot 21:47.

## Waarom

Een echte communicator kan geen twee sessies tegelijk hebben. De backend rekent er nu goed mee (per sessie), maar
#6 toont rondjes die elkaar overlappen, en een toekomstige regel over sessies op volgorde kan erover struikelen.

## Aanpak

Laat een volgende stap pas beginnen na het einde van de vorige (de vorige stap onthouden in de `--log-store`, of
alle stappen samen terugrekenen vanaf nu).
