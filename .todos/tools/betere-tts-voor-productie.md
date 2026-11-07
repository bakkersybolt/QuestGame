---
aangemaakt: 2026-11-07
bron: sprint 5 (voorbereiding)
prioriteit: laag
gerelateerd:
  - tools/make_phrases.py
  - .docs/sprints/sprint-5-onboarding/bouwplan.md
---

# Een betere stem voor productie

Sprint 5 maakt de zinnen van de computerstem met macOS `say` (Xander) en een robot-effect in Python. Dat is goed genoeg voor de PoC, maar klinkt vlak.

**Wat:** een tweede engine in `tools/make_phrases.py` (`--engine <dienst>`) die een betere TTS-dienst gebruikt (bijv. een cloud-TTS met een Nederlandse stem), met dezelfde uitvoer (mono 16 kHz 16 bit WAV in `firmware/data/phrases/`). Firmware en backend veranderen niet.

**Let op:** een API-sleutel hoort in de `.env` in de projectroot, nooit in git.
