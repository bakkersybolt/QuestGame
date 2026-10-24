---
onderwerp: Beheer
categorie: beheer
trefwoorden: [beheer, beheertaken, onderhoud, database, poorten, problemen, storing]
code:
  - backend/app/
bijgewerkt: start
---

# Beheer

Taken voor wie de app beheert, en wat te doen bij veelvoorkomende problemen. Elke nieuwe beheertaak of elk nieuw CLI-commando komt in deze tabel (skill `documentatie`).

## Beheertaken

| Taak | Hoe | Wie |
| :--- | :--- | :--- |
| Poorten bekijken of een nieuw poortblok kiezen | `appcreator ports` / `appcreator ports --reassign` | ontwikkelaar |
| Database starten | `docker compose up -d postgres` | ontwikkelaar |
| Database leegmaken (ontwikkeling) | `docker compose down -v` (verwijdert alle gegevens) | ontwikkelaar |
| Firmware op een ESP32 zetten | `appcreator flash` (`--env prod` voor productie) | ontwikkelaar |
| Apparaat instellen of opnieuw instellen | `backend/.venv/bin/python tools/provision_device.py --name "<naam>"` of `--device-id <id>` | ontwikkelaar |
| Wachtwoord van de app instellen | Lokaal `APP_PASSWORD=<wachtwoord>` in `backend/.env` (leeg = geen inloggen, alleen met `DEBUG` aan); productie: in het GitHub-secret `APP_SECRETS`. Een nieuw wachtwoord logt iedereen uit | beheerder |
| Apparaat terug naar fabrieksinstellingen | `{"factory_reset":true}` in de seriële monitor | ontwikkelaar |
| Broker leegmaken (ontwikkeling) | `docker compose down -v`: alle accounts van apparaten zijn weg; stel ze opnieuw in | ontwikkelaar |

## Problemen

| Probleem | Oplossing |
| :--- | :--- |
| `appcreator dev` meldt dat een poort in gebruik is | `lsof -i :<poort>` toont het proces; stop het, of kies een nieuw blok met `appcreator ports --reassign` |
| Apparaat blijft offline | `appcreator dev` toont `[esp32]`: staat er "WiFi verbonden"? Zelfde 2,4 GHz-netwerk als de laptop? Firewall van macOS voor Docker toegestaan? |
| Led knippert snel | Het apparaat is niet ingesteld: draai `tools/provision_device.py` |
| Backend: "Broker weigert de verbinding" | `MQTT_ADMIN_PASSWORD` in `.env` is veranderd na de eerste start van de broker. Zet het oude terug, of `docker compose down -v` en stel de apparaten opnieuw in |
| Berichten van een apparaat worden genegeerd | Andere contractversie (`v`) dan de backend: flash de nieuwe firmware |
| Backend start niet: "APP_PASSWORD is leeg terwijl DEBUG uit staat" | Zet `APP_PASSWORD` (productie: in `APP_SECRETS`), of lokaal `DEBUG=true` |
| Tools geven "Inloggen mislukt" | `APP_PASSWORD` in de omgeving of `backend/.env` is anders dan dat van de draaiende backend |
| De frontend krijgt geen antwoord van de API | Draait de backend op `BACKEND_PORT`? Staat `VITE_PROXY_TARGET` goed? Zie [configuratie.md](configuratie.md) |
