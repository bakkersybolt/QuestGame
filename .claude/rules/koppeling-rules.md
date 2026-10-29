---
paths:
  - "contract/**/*"
  - "firmware/**/*"
  - "backend/app/iot/**/*"
  - "tools/**/*"
  - "mosquitto/**/*"
---

# Koppeling hardware ↔ backend

De ESP32 en de backend praten alleen via de MQTT-broker (Mosquitto), volgens het contract in `contract/messages.json`. Er is geen andere weg: geen HTTP vanaf het apparaat, geen directe verbinding met de database.

## Het contract is de bron

- Een bericht, topic, commando of foutcode verandert **eerst** in `contract/messages.json`, daarna op alle plekken tegelijk: `firmware/lib/contract/`, `backend/app/iot/contract.py`, `tools/` en de frontend. Gebruik de skill `device-koppeling`; die heeft de volledige lijst.
- `backend/tests/test_contract.py` faalt als firmware, backend en contract uit elkaar lopen. Versoepel die test nooit om een sprint af te ronden.
- Elk bericht heeft het veld `v`. Een wijziging die oude firmware breekt (veld weg, betekenis anders) verhoogt `version`; een nieuw optioneel veld niet. De backend accepteert alleen berichten met de huidige versie. Apparaten die nog oude firmware hebben, worden dan genegeerd tot ze bijgewerkt zijn. Meld dat aan de gebruiker.

## Topics

- Altijd `devices/<device_id>/<kind>`. Een apparaat mag alleen op zijn eigen topics publiceren en alleen zijn eigen `cmd` lezen. Dat dwingt de broker af met een rol per apparaat (`backend/app/iot/dynsec.py`).
- `status` en `info` zijn *retained*: de backend ziet na een herstart meteen welke apparaten online zijn. `status: offline` komt van de broker zelf (last will). Publiceer dat niet vanuit de backend.
- Telemetrie en logs met QoS 0, commando's, acks en status met QoS 1.

## Accounts en geheimen

- Elk apparaat heeft een eigen MQTT-account. Dat maakt de backend aan bij het aanmaken van een apparaat, via de dynamic security van Mosquitto. Bewerk nooit met de hand `dynamic-security.json` of een wachtwoordbestand.
- Het wachtwoord van een apparaat wordt één keer getoond en daarna alleen nog op het apparaat bewaard (NVS). Vergeten = nieuw wachtwoord via "wachtwoord vernieuwen" en opnieuw instellen.
- Het beheeraccount van de backend (`MQTT_ADMIN_PASSWORD`) staat alleen in `.env` (lokaal) of in de serveromgeving (productie). Nooit in code, docs of logs.

## Ontwikkelen zonder hardware

- `tools/simulate_device.py` gedraagt zich als de firmware. Een nieuw bericht of commando werkt eerst in de simulator; pas daarna wordt de firmware geflasht. Houd beide gelijk.
- Agents mogen compileren (`pio run`) en native testen (`pio test -e native`). Agents mogen nieuwe firmware via OTA naar het **dev-bord** sturen met `appcreator flash --env ota` (host uit `OTA_HOST` in de `.env` in de projectroot), maar alleen na een geslaagde `pio run -e dev`, `pio run -e prod` en `pio test -e native`. Controleer daarna zelf dat de nieuwe versie draait en verbonden is: `firmware`, `online` en `reset_reason` van het apparaat (API `GET /api/v1/devices/<id>` of de tabel `devices`). Nooit via USB flashen, nooit `-t erase`, nooit naar een ander apparaat dan `OTA_HOST`, nooit een testbuild met `BOOT_GUARD_SELFTEST_FAIL` zonder dat de gebruiker erom vraagt. Meld elke upload aan de gebruiker (versie en wat er veranderde). Werkt OTA niet (geen `OTA_HOST`/`OTA_PASSWORD`, bord onbereikbaar), vraag dan de gebruiker om te flashen. De eindtest op de hardware, met een checklist, blijft bij de gebruiker. Vraag daarom aan het eind van een taak om een test op het apparaat, met een korte checklist van wat de gebruiker in `appcreator dev` moet zien.
