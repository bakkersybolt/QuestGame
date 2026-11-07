---
onderwerp: Stem van de communicator
categorie: onderdeel
trefwoorden: [stem, zinnen, phrases, wav, play_phrase, say, littlefs, uploadfs, speaker, mode, kop]
code:
  - contract/messages.json
  - tools/make_phrases.py
  - firmware/data/phrases/
  - firmware/src/voice.cpp
  - firmware/src/head.cpp
  - firmware/lib/wav/
bijgewerkt: sprint-6
---

# Stem van de communicator

De communicator spreekt vaste zinnen uit als WAV-bestand. De teksten staan één keer in het contract (`phrases`); de stem wordt op de laptop gemaakt en met het bestandssysteem op de controller gezet.

## Wanneer spreekt hij

| Moment | Zin |
| :--- | :--- |
| Aanzetten in `unlinked` (ook zonder wifi) | `not_connected_log_in`: "Niet verbonden. Log in." |
| `mode` wisselt naar `unlinked` (bijv. onboarding opnieuw) | `not_connected_log_in` |
| `mode` wisselt naar `low_energy` (net gekoppeld) | `connected_low_energy`: "Verbonden. Energie laag." |
| `mode` komt opnieuw met dezelfde waarde (retained, na herverbinden) | niets |
| Commando `play_phrase` | de gevraagde zin |

De communicator beslist dit zelf; de backend publiceert alleen `mode` en stuurt bij het koppelen geen `play_phrase`. De laatste `mode` staat in NVS, zodat de kop na aanzetten meteen klopt. Hetzelfde `play_phrase`-commando-id nog eens krijgt alleen een ack.

## Zinnen maken

`backend/.venv/bin/python tools/make_phrases.py` leest `phrases`, laat de engine (`--engine say`, macOS `say -v Xander`) elke tekst uitspreken, maakt er een robotstem van (ringmodulatie op 70 Hz plus een kort metalen echo, in puur Python) en schrijft mono 16 kHz 16 bit naar `firmware/data/phrases/<sleutel>.wav`. De WAV's staan in git. `--check` meldt ontbrekende bestanden, `--only <sleutel>` maakt één zin opnieuw. Een andere engine is een klasse met `synthesize(text) -> bytes` in `ENGINES`; firmware en backend veranderen dan niet.

Op de controller zetten: `cd firmware && pio run -e ota -t uploadfs` (via wifi) of `-e dev` via USB. Dat wist de hele LittleFS-partitie, ook het [continue log](logboek.md): doe het pas als de communicator thuis alles heeft verstuurd (logregel "Log: alles bevestigd").

## Afspelen

`voice` leest de header (`lib/wav`, alleen mono 16 kHz 16 bit) en speelt de samples in stukjes van 512 bytes via I2S naar de MAX98357, op een vast volume van 40 %. Een nieuwe zin onderbreekt de vorige. Ontbreekt het bestand of is het geen geldige WAV, dan klinkt een korte piep, komt er een logregel (onderdeel `speaker`) en antwoordt `play_phrase` met `not_found`.

De simulator logt "🔊 <tekst>" op dezelfde momenten.

## Zie ook

- [Firmware](firmware.md)
- [Koppeling met de hardware](koppeling.md)
