# Verslag fase 1 – Fundament

## Agent
- **Branch:** `sprint/6b-metingen`, in de hoofdwerkmap.
- **Commits:** e628d61, 14125c9, 8471ba5, 4d03e7d, 82c6d67, a6a6b33.
- **Gebouwd:** zie "Stand na fase 1" in het bouwplan.
- **Controles:** pytest 1367 passed; ruff schoon. Frontend: lint, build en test geslaagd (683 tests). Laatste volledige run op a6a6b33.
- **Gedrag gelijk gebleven:** in de bestaande tests is geen verwachte waarde veranderd, behalve de migratieversie in `test_migrations.py`.

## Afwijkingen
- Een test die van de datum afhing faalde al op `main` (`test_console.py::test_last_20_messages_newest_first`) en blokkeerde de pre-commit-hook. De agent heeft hem gerepareerd.
- De reeks staat als drie platte sleutels `series_reward_1..3`.
- Volgorde in het menu: Apparaten, Metingen, Rondjes.
- Extra velden in de schema's: `evaluated_at`, `passed_changed` en `skipped_receiving`.
- Het backend-testbestand heet `test_game_settings_defs.py`, zodat `test_game_settings.py` vrij blijft voor track C.

## Werkwijze
- **Goed:** een volledig fundament in één run, inclusief de backfill-migratie en de contracttests.
- **Minder goed:** een test die van de datum afhangt brak op `main` en hield de hook tegen.
- **Voorstellen:**
  1. Een vaste "nu" in `conftest.py`.
  2. De pre-commit-hook laten testen wat gestaged is (`git stash --keep-index`).
  3. Bij `generate:types` de backend altijd met `DEBUG=true` starten, zodat de diff van `schema.d.ts` stabiel blijft.
  4. De zsh-valkuil met `git add $FILES` in de werkafspraken zetten.
