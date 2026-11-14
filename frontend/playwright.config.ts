import { fileURLToPath } from 'node:url'

import { defineConfig, devices } from '@playwright/test'

import { E2E_PASSWORD } from './e2e/support/mocks'

/**
 * End-to-end tests (`npm run test:e2e`): a test backend on 8210 and Vite on 5310 (the e2e ports in CLAUDE.md).
 *
 * - The backend uses its own SQLite file (fresh per run, migrated by Alembic at startup), login on with the
 *   password `e2e`, and `EXTERNAL_FIXTURES_DIR`: it answers PDOK, Nominatim and Overpass from the playfield
 *   fixtures and never goes online.
 * - It connects to the local broker (port and admin account from the root `.env`, `docker compose up -d mosquitto`).
 *   `devices-live.spec.ts` and the flows below start the device simulator against it
 *   (`e2e/support/simulator.ts`); the other specs do not need the broker.
 * - The browser blocks map tiles and serves a placeholder instead (`e2e/support/mocks.ts`).
 * - Uses the installed Google Chrome (`channel: 'chrome'`), so no browser download is needed.
 * - `E2E_FRONTEND_ONLY=1 npx playwright test`: only Vite, no backend or broker, and only the specs that mock every
 *   API call in the browser (`FRONTEND_ONLY_SPECS`). The normal run includes them too.
 * - `compass.spec.ts`, `outings.spec.ts`, `metrics.spec.ts` and `onboarding.spec.ts` (with the simulator, they link the player and draw a
 *   polygon) run after all other specs: `compass` and `outings` in project `flows`, `metrics` and then `onboarding` in `flows-last`.
 */
const BACKEND_PORT = Number(process.env.E2E_BACKEND_PORT) || 8210
const FRONTEND_PORT = Number(process.env.E2E_FRONTEND_PORT) || 5310
const backendDir = fileURLToPath(new URL('../backend', import.meta.url))
const fixturesDir = fileURLToPath(new URL('../backend/tests/fixtures/playfield', import.meta.url))
const dbFile = fileURLToPath(new URL('./node_modules/.tmp/e2e.sqlite', import.meta.url))
/** Specs that never reach the backend (all API calls mocked with `page.route`). */
const FRONTEND_ONLY_SPECS = ['player-screens.spec.ts']
const frontendOnly = process.env.E2E_FRONTEND_ONLY === '1'
/** Specs that leave shared state behind; projects `flows` and `flows-last` run them after the others, in this order. */
const FLOW_SPECS = ['compass.spec.ts', 'outings.spec.ts']
// Alphabetical within a project: metrics (after outings, whose #6 counts all outings) before onboarding
const LAST_FLOW_SPECS = ['metrics.spec.ts', 'onboarding.spec.ts']
const chrome = { ...devices['Desktop Chrome'], channel: 'chrome' }

const backendServer = {
  // A fresh database per run: remove the file, then the backend migrates the empty database
  command: `rm -f "${dbFile}" && mkdir -p "$(dirname "${dbFile}")" && .venv/bin/uvicorn app.main:app --port ${BACKEND_PORT}`,
  cwd: backendDir,
  url: `http://localhost:${BACKEND_PORT}/api/v1/health`,
  reuseExistingServer: false,
  timeout: 60_000,
  env: {
    DATABASE_URL: `sqlite+aiosqlite:///${dbFile}`,
    MQTT_ENABLED: 'true',
    DEBUG: 'true',
    APP_PASSWORD: E2E_PASSWORD,
    EXTERNAL_FIXTURES_DIR: fixturesDir,
    CORS_ORIGINS: `["http://localhost:${FRONTEND_PORT}"]`,
  },
}
const frontendServer = {
  command: 'npx vite',
  url: `http://localhost:${FRONTEND_PORT}`,
  reuseExistingServer: false,
  timeout: 60_000,
  env: {
    FRONTEND_PORT: String(FRONTEND_PORT),
    VITE_PROXY_TARGET: `http://localhost:${BACKEND_PORT}`,
  },
}

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: [['list']],
  timeout: 30_000,
  use: {
    baseURL: `http://localhost:${FRONTEND_PORT}`,
    trace: 'retain-on-failure',
  },
  projects: frontendOnly
    ? [{ name: 'chrome', use: chrome, testMatch: FRONTEND_ONLY_SPECS }]
    : [
        { name: 'chrome', use: chrome, testIgnore: [...FLOW_SPECS, ...LAST_FLOW_SPECS] },
        // After the others: the flows change shared state (they draw a polygon, which
        // play-area*.spec.ts expect to be absent). `--no-deps` runs a flow on its own.
        { name: 'flows', use: chrome, testMatch: FLOW_SPECS, dependencies: ['chrome'] },
        { name: 'flows-last', use: chrome, testMatch: LAST_FLOW_SPECS, dependencies: ['flows'] },
      ],
  webServer: frontendOnly ? [frontendServer] : [backendServer, frontendServer],
})
