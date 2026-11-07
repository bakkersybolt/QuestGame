---
aangemaakt: 2026-11-07
bron: agent (debug-diagnose)
prioriteit: middel
bestanden:
  - firmware/src/remote_log.cpp
  - firmware/src/mqtt_link.cpp
  - firmware/src/main.cpp
---

# Logs bewaren terwijl de controller geen verbinding heeft

## Wat

- `remote_log` stuurt een regel alleen over MQTT als de controller verbonden is. Wat hij logt zonder wifi, bijvoorbeeld tijdens een `test_gps` buiten, komt nooit in het berichtenlogboek van de Debug-tab.
- Voorstel: een kleine ringbuffer (bijv. 50 regels in PSRAM) met de tijd sinds het opstarten. Die wordt na het verbinden verstuurd, met een veld of voorvoegsel dat zegt dat de regel van eerder is.
- Ook: de regels die nu alleen via `Serial.printf` gaan (`mqtt_link.cpp`, het begin van `setup()` in `main.cpp`) omzetten naar `LOG_*`, zodat ze ook in de app komen.

## Waarom

Bij het zoeken naar de fout in de GPS en de microfoon wil je zien wat er buiten gebeurde. Het continue log staat sinds sprint 6 op LittleFS (besluit 2026-11-07, `.docs/ontwerp/03-hardware-en-koppeling.md`).

## Hoe te controleren

Zet de wifi uit, laat de controller een paar regels loggen en zet de wifi weer aan. De regels moeten daarna op de Debug-tab staan, in de goede volgorde.
