#!/usr/bin/env bash
set -e

# Stop alle achtergrondprocessen bij afsluiten (Ctrl+C)
cleanup() {
    echo ""
    echo "🛑 Ontvangen stop signaal, alle services afsluiten..."
    kill $(jobs -p) 2>/dev/null || true
    wait 2>/dev/null || true
    echo "✓ Alle services gestopt."
}
trap cleanup EXIT INT TERM

echo "🚀 AppCreator Dev Server starten voor QuestGame..."

# Lees de poorten uit de .env in de projectroot (dezelfde die Docker Compose en Vite gebruiken)
if [ -f .env ]; then
    set -a
    . ./.env
    set +a
fi
BACKEND_PORT="${BACKEND_PORT:-8200}"
FRONTEND_PORT="${FRONTEND_PORT:-5300}"
export BACKEND_PORT FRONTEND_PORT


# 1. Database (PostgreSQL) en MQTT-broker (Mosquitto) starten via Docker
if command -v docker &> /dev/null && [ -f docker-compose.yml ]; then
    echo "📦 Containers starten..."
    docker compose up -d postgres mosquitto
fi



# 2. FastAPI Backend starten
echo "🐍 Backend starten op http://localhost:${BACKEND_PORT}..."
if [ -f "backend/.venv/bin/uvicorn" ]; then
    (cd backend && .venv/bin/uvicorn app.main:app --reload --port "$BACKEND_PORT" 2>&1 | sed -e 's/^/[backend ] /') &
elif [ -f "backend/.venv/bin/python" ]; then
    (cd backend && .venv/bin/python -m uvicorn app.main:app --reload --port "$BACKEND_PORT" 2>&1 | sed -e 's/^/[backend ] /') &
elif command -v uvicorn &> /dev/null; then
    (cd backend && uvicorn app.main:app --reload --port "$BACKEND_PORT" 2>&1 | sed -e 's/^/[backend ] /') &
else
    echo "⚠️  Geen uvicorn gevonden in backend/.venv. Installeer dependencies met: cd backend && pip install -r requirements.txt"
fi



# 3. Vue 3 Frontend starten
echo "⚡ Frontend starten op http://localhost:${FRONTEND_PORT}..."
if [ -d "frontend" ]; then
    if command -v pnpm &> /dev/null && [ -f "frontend/pnpm-lock.yaml" ]; then
        (cd frontend && pnpm run dev 2>&1 | sed -e 's/^/[frontend] /') &
    else
        (cd frontend && npm run dev 2>&1 | sed -e 's/^/[frontend] /') &
    fi
fi


echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Services draaien:"

echo "   • Frontend UI:   http://localhost:${FRONTEND_PORT}"


echo "   • Backend API:   http://localhost:${BACKEND_PORT}"
echo "   • API Docs:      http://localhost:${BACKEND_PORT}/docs"


echo "   • PostgreSQL:    localhost:${POSTGRES_PORT:-5434}"

echo "   • MQTT-broker:   localhost:${MQTT_PORT:-1885} (logs van apparaten en USB: gebruik appcreator dev)"
echo "   Druk op Ctrl+C om alle services te stoppen."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Wacht tot processen klaar zijn of Ctrl+C wordt ingedrukt
wait
