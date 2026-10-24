# Hardware en koppeling

De basis (firmware, broker, contract, instellen via USB) staat in `docs/onderdelen/koppeling.md`. Hier staat wat deze app er bovenop nodig heeft.

## Hardware-stack

| Onderdeel | Keuze | Aansluiting | Opmerking |
| :--- | :--- | :--- | :--- |
| Microcontroller | <ESP32 / S3 / C3, ontwikkelbord of eigen print> | | |
| <sensor of actuator> | <type> | <I2C / SPI / GPIO / analoog, pin> | <bereik, nauwkeurigheid> |

Voeding: <netstroom / batterij (deep sleep: hoe vaak wakker?)>
Plek: <binnen / buiten, wifi-bereik>

## Koppeling

- Aantal en plek: <hoeveel apparaten, thuisnetwerk of via internet>
- Verbinding: <wifi + MQTT / ook BLE>
- Instellen: <USB (tools/provision_device.py) / BLE / wifi-instelpagina>, door <wie>
- Besluit BLE: <ja (waarvoor) / nee (waarom niet)>

## Functies

| Meting | Sleutel in telemetrie | Eenheid | Hoe vaak |
| :--- | :--- | :--- | :--- |
| <wat> | <key> | <eenheid> | <interval> |

| Commando | Argumenten (grenzen) | Wat het apparaat doet | Bevestiging |
| :--- | :--- | :--- | :--- |
| <naam> | <arg: min-max, standaard> | <actie> | <ack direct / na afloop> |

Zelf beslissen op het apparaat: <bijv. drempels, of "niets">

## Zonder verbinding

<metingen bewaren of laten vallen; veilige stand van de actuatoren>

## Updates

<USB (appcreator flash) / OTA (eigen plak)>

## Fouten en veiligheid

<dubbele of late commando's; harde grenzen in de firmware>

## Contractwijzigingen

| Wijziging | Soort | Plak |
| :--- | :--- | :--- |
| <bijv. meting temperature> | <meting / commando / foutcode> | <#nr uit de bouwvolgorde> |
