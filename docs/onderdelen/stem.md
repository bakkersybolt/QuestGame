---
onderwerp: Stem van de communicator
categorie: onderdeel
trefwoorden: [stem, zinnen, phrases, wav, play_phrase, say, littlefs, uploadfs, speaker, mode]
code:
  - contract/messages.json
  - firmware/data/phrases/
  - firmware/platformio.ini
bijgewerkt: sprint-5-fundament
---

# Stem van de communicator

Concept (sprint 5, fase 1): het contract staat, track E bouwt de stem en vult dit bestand aan.

## Hoe het werkt

- De vaste zinnen staan één keer in het contract onder `phrases` (sleutel en tekst), bijvoorbeeld `not_connected_log_in` = "Niet verbonden. Log in.".
- De communicator speelt een zin als WAV-bestand uit LittleFS (`board_build.filesystem = littlefs`), bij een wisseling van `mode` of met het commando `play_phrase`.
- Ontbreekt het bestand, dan antwoordt het apparaat met de foutcode `not_found`.

## Zie ook

- [Koppeling met de hardware](koppeling.md)
- [Firmware](firmware.md)
