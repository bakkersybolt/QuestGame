---
aangemaakt: 2026-11-14
bron: gebruiker
prioriteit: middel
bestanden:
  - frontend/package.json
  - backend/pyproject.toml
---

# Afhankelijkheden automatisch installeren na een merge

## Wat

Zorg dat `npm install` (frontend) en zo nodig de Python-afhankelijkheden (backend) vanzelf worden bijgewerkt in de hoofdmap. Dat moet gebeuren zodra een merge naar `main` `package.json`/`package-lock.json` of de backend-afhankelijkheden verandert.

## Waarom

Na de merge van `feat/paneelstijl` startte de frontend niet: `@fontsource/barlow-condensed` stond wel in `package.json`, maar was in de hoofdmap niet geïnstalleerd. Omdat worktrees naar de `node_modules` en `.venv` van de hoofdmap linken, merk je het pas als iemand de app in de hoofdmap start.

## Aanpak

- Een `post-merge` git-hook die met `git diff --name-only ORIG_HEAD HEAD` controleert of `frontend/package*.json` of de backend-afhankelijkheden zijn veranderd, en dan `npm install` of `pip install` draait. Hooks worden niet meegecommit, dus zet je hem bijvoorbeeld via `core.hooksPath` op een map in de repo.
- Of neem het op als vaste stap bij het afsluiten van een sprint of worktree (skill `sprint-plan`, de projectcontext over parallelle sessies). Volgens `CLAUDE.md` kan dat alleen na akkoord.
- Let op: npm slaat installatiescripts over (bijv. esbuild) totdat je ze goedkeurt met `npm install-scripts approve`.
