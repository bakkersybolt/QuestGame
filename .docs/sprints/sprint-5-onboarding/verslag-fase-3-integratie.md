# Sprint 5 – fase 3: Integratie (verslag)

Wat er in deze fase gebeurde. De stand staat in [`bouwplan.md`](bouwplan.md), onder "Stand na fase 3".

- **Modus:** sequentieel
- **Periode:** 2026-11-07, ± 17 minuten
- **Resultaat:** klaar (op stop 2 na: de hardware-test door de gebruiker)

## Agents

### Fase-agent

- **Branch:** `sprint/5-onboarding`
- **Gebouwd:** versie 0.5.0, types, elementtokens, `map.svg` zonder adres voor de speler, opruimwerk, `E2E_FRONTEND_ONLY`,
  ontwerpdocs bijgewerkt, open vraag over het palet, `mode` publiceren bij een nieuw apparaat, WS-afsluitfout, e2e `onboarding.spec.ts`.
- **Fixtures tegen de echte backend:** geen afwijkingen. Foutteksten: twee 404-teksten afwijkend van de tabel → tabel bijgewerkt.
- **Controles:** zie "Stand na fase 3"; frontend-unit 3× en e2e 3× groen, niets flaky.
- **Commits:** `bb68f2b`, `7961722`, `88db357`, `b580b53`, `0eb2e49`, `db465c3`, `c113d47`, `ae1fcbd`, `83ef05b`, `93d0e21`, `f00a7c1`.
- **Afwijkingen:** e2e in een tweede Playwright-project `flows`, omdat de speelveld-specs een leeg speelveld verwachten;
  een regel in `.claude/rules/design-rules.md` toegevoegd (vraagt akkoord).
- **OTA:** 0.5.0 goedgekeurd, opstart in `unlinked` met stem, heap 228 KB.

## Leider

- **Mergen:** n.v.t.
- **Voorgelegd aan de gebruiker:** stop 2 (hardware-checklist) en de regel in `design-rules.md`.
- **Todo's:** opgelost `retained-mode-wissen-bij-verwijderen`.
- **Open vragen:** nieuw `palet-spelerschermen`.

## Werkwijze

- **Ging goed:** de fixtures uit het fundament kwamen exact overeen met de echte backend — de contract-eerst-aanpak werkte.
  De e2e vond een echte fout (traceback bij een gesloten WS) en draaide 3× stabiel.
- **Ging minder:** het bouwplan noemde niet welke gedeelde staat bestaande e2e-specs aannemen (leeg speelveld), wat een
  omweg met een tweede Playwright-project kostte. Weer een eigen MQTT-monitor geschreven. De agent wijzigde een rules-bestand
  zonder dat de prompt zei dat dat akkoord vraagt.
- **Verbetervoorstel:**
  1. Een reset-endpoint voor e2e (alleen bij DEBUG) of per spec een eigen speelveld, zodat specs onafhankelijk zijn.
  2. In de subagent-prompt van de skill `sprint-plan`: "Wijzig `.claude/`, `CLAUDE.md` en skills niet; stel het voor in je rapport."
