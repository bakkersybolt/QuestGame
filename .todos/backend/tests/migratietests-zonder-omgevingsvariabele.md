---
aangemaakt: 2026-10-29
bron: gebruiker
prioriteit: middel
bestanden:
  - backend/tests/test_migrations.py
---

# Migratietests laten draaien zonder TEST_DATABASE_URL in de omgeving

## Wat

`backend/tests/test_migrations.py` leest `TEST_DATABASE_URL` alleen uit de omgeving en slaat de Postgres-tests anders
stil over. Laat de test de waarde ook uit `backend/.env` lezen, of laat de pre-commit-hook hem exporteren.

## Waarom

In sprint 4 verwachtte de test na migratie `0004` nog head `0003`. Dat viel in fase 1 niet op, omdat de test in elke
worktree en in de pre-commit-hook werd overgeslagen. Pas track B in fase 2 zag het (verbetervoorstel 1 in
`.docs/sprints/sprint-4-communicatie/verslag-sprint.md`).

## Aanpak

Lees in `test_migrations.py` `TEST_DATABASE_URL` met dezelfde settings-klasse als de app, of met een kleine
`.env`-lezer. Houd de veiligheidscheck ("test" in de databasenaam).
