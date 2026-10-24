# QuestGame

Een quest-game (werknaam QuestGame) voor kinderen van 8 tot 12 jaar die hen zonder telefoon naar buiten stuurt. Binnen schrijft Claude een hoofdstuk van een doorlopend verhaal met een quest; buiten meet een zelfgebouwde ESP32-controller of de quest echt is gedaan, en terug thuis synchroniseert hij en gaat het verhaal verder. De eerste versie is een proof-of-concept: een speelveld tekenen met plekken uit OpenStreetMap, een quest laten genereren, meten hoelang de speler buiten was en rennen herkennen. Het ontwerp staat in [`.docs/ontwerp/`](.docs/ontwerp/README.md), de bouwvolgorde in [`.docs/sprints/overzicht.md`](.docs/sprints/overzicht.md).

Gegenereerd met **AppCreator CLI**; bevat regels en skills voor Claude Code.

## 🚀 Snelle Start

Start alle onderdelen met gecombineerde logs:
```bash
appcreator dev   # of ./dev.sh
```

Deze app heeft een eigen poortblok, zodat hij naast andere apps kan draaien. De poorten staan in `.env` in de projectroot; `appcreator ports` toont ze.

<!-- appcreator:ports:start -->
| Onderdeel | Poort |
| :--- | :--- |
| Frontend (Vite) | 5300 |
| Backend (FastAPI) | 8200 |
| PostgreSQL | 5434 |
<!-- appcreator:ports:end -->

### Backend (FastAPI)
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate  # Op Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8200
```
API documentatie is direct beschikbaar op: `http://localhost:8200/docs` en health status op `http://localhost:8200/api/v1/health`.

### Frontend (Vue 3 + Vite + Tailwind + Shadcn)
```bash
cd frontend
npm install
npm run dev
```
Applicatie opent op: `http://localhost:5300`

### Embedded Firmware (ESP32)
```bash
pio run --target upload
pio device monitor -b 115200
```

### Docker Compose
Start de database met:
```bash
docker compose up -d postgres
```
De host-poort staat in `POSTGRES_PORT` in `.env`.

---

## 🤖 Ontwikkelen met een AI-assistent

De regels en skills voor Claude Code staan hier:

| Assistent | Projectcontext | Skills |
| :--- | :--- | :--- |
| Claude Code | `CLAUDE.md` en `.claude/rules/` | `.claude/skills/` |

Werk in deze volgorde:

1. `/init-project` controleert de ontwikkelomgeving.
2. `/brainstorm-architect` is de ontwerpsessie: in rondes worden het doel, de gebruikers, het datamodel, de API en de schermen uitgediept. De uitkomst staat in `.docs/ontwerp/` (één bestand per onderdeel) en de bouwvolgorde in `.docs/sprints/overzicht.md`.
3. `/sprint-plan` bereidt per sprint een bouwplan voor en voert de sprint uit met subagents. Losse plakken bouw je met `/feature-builder`.

Hoe de app werkt staat in `docs/`; hulpartikelen voor gebruikers staan in `frontend/src/content/help/`. Beide worden bijgehouden met de skill `documentatie`.
