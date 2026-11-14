# Verslag fase 2 – Tracks

| Track | Commit | Eigendom | Tests (eigen run) |
| :--- | :--- | :--- | :--- |
| A sensor_minutes | 7861bd5 | 1 buiten (`cli/__init__.py`, toegestaan) | pytest 1376 |
| B Metrics-API | 8765d0a | 0 buiten | pytest 1387 |
| C Spelinstellingen | 5f5451a | 0 buiten | pytest 1375 |
| D Tegels en tijdlijn | 99e46a1 | 0 buiten | vitest 709 |
| E Tab Instellingen | fdd79e3 | 0 buiten | vitest 696 |

## Leider
- Merge-volgorde: eerst A en C, dan B, dan D en E. Er waren geen conflicten.
- Controles na elke stap: allemaal groen. Na de laatste merge: pytest 1405, frontend 722.
- Afwijkingen en open punten: zie "Nog open voor fase 3" in het bouwplan.

## Werkwijze
- **Goed:**
  - Er waren geen eigendomsconflicten.
  - De afgesproken emit tussen D en E werkte zonder overleg.
  - Elke track kwam klaar binnen ongeveer 10 minuten.
- **Minder goed:**
  - De shell-guard weigert heredocs, ook voor bewerkingen met Python. Drie agents liepen daar los van elkaar tegenaan.
  - In een worktree draait de pre-commit-hook alleen de docs-check, terwijl de prompt zei dat hij de hele suite draait.
  - Het schema miste velden die de UI nodig had (`log_received_at`). Het fundament had dat kunnen zien door elk element van de schets langs de schema's te lopen.
- **Voorstellen:**
  1. Zet in de trackprompt: "gebruik Edit/Write voor bestanden, geen heredocs".
  2. Corrigeer de tekst over de pre-commit-hook in worktrees, of laat de hook daar ook de suite draaien.
  3. Breid de fundament-check in de skill `sprint-plan` uit: elk getekend element van de schets moet een bronveld in een schema hebben.
