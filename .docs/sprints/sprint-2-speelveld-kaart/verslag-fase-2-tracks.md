# Sprint 2 – Verslag fase 2: Tracks A–D

## Uitvoering
Vier subagents parallel, elk in een eigen worktree vanaf `7c9b085`.

| Track | Branch-eind | Duur | Tests (eigen run) | Buiten eigendom |
| :--- | :--- | :--- | :--- | :--- |
| A Kaartmotor | `8c68775` | ±10 min | pytest 361 | `docs/README.md` (indexregel) |
| B Speelveld-API | `f2430c8` | ±12 min | pytest 414 | verwijderde todo (stond in opdracht, niet in bouwplan) |
| C Editor | `83c7fa8` | ±17 min | vitest 275, e2e 1 | – |
| D Doelen en kaart | `cc467ae` | ±7 min | vitest 255, e2e 1 | – |

- A: golden test op Meenscharweg geeft de 10 doelen; visuele check: inhoudelijk gelijk, bedoelde verschillen (masker op veelhoek, rand, cirkel bovenop, bronvermelding).
- B kon `docs/onderdelen/pdok.md` niet committen (doc-hook eist een indexregel in `docs/README.md`); de leider heeft het bestand en de regel toegevoegd (`9b6336e`).

## Leider
- Merge in stappen A → B (pytest 361 → 450, ruff schoon), C → D (vitest 275 → 312, lint/build schoon), daarna e2e 1/1 en pytest 453. Geen conflicten.
- Tussendoor stonden er niet-gecommitte wijzigingen van de gebruiker in de hoofdmap (verhuizing `.docs/brainstorm` → `.docs/game-design`). Na akkoord als aparte commit meegenomen.

## Werkwijze
- **Goed:** strikte eigendomslijsten gaven nul conflicten; de fixtures van fase 1 lieten C en D zonder backend bouwen; `check_ownership.py` maakte de controle een seconde werk.
- **Minder goed:** de pre-commit doc-hook (index in `docs/README.md`, max 400 woorden, werkende links) stond niet in de opdracht en botste met de eigendom van A en B. De pre-commit-hook draait de hele suite, dus deelcommits falen zolang iets anders rood is. Shadcn-componenten (`Tabs`, `Slider`, `Select`) waren niet geïnstalleerd; dat hoort in het fundament.
- **Voorstellen:**
  1. Fundament legt de indexregels van alle nieuwe docs vooraf in `docs/README.md` (of de index wordt gegenereerd); zet de doc-hookregels in de standaard subagentprompt.
  2. Fundament installeert alle shadcn-componenten die de tracks nodig hebben (checklist in `sprint-plan` mode 1).
  3. Gebruiker werkt tijdens een sprint niet in de hoofdmap (al afspraak in `CLAUDE.md`).
