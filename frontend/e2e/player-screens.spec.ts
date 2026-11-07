import { readFile } from 'node:fs/promises'

import { expect, test, type Page, type Route, type WebSocketRoute } from '@playwright/test'

import { blockExternal } from './support/mocks'

/**
 * The player screens (#10, #2, #11, `/start`) against the fixtures, with every API call mocked in the browser
 * (Playwright `route`): the e2e backend runs, but these tests never reach it. Without backend and broker:
 * `E2E_FRONTEND_ONLY=1 npx playwright test` (see `playwright.config.ts`). The flow with the real backend and the
 * simulator is `onboarding.spec.ts` (sprint 5, phase 3).
 *
 * `SCREENSHOT_DIR=<map> npm run test:e2e -- player-screens` also saves a screenshot per screen (1180 × 820) to
 * compare with the mockups by eye; the suite itself has no pixel test.
 */

/*
 * The states below are copies of `src/test/fixtures/console.ts` and `auth.ts`: those files use the `@/` alias, which
 * the Node tsconfig of the e2e tests (`tsconfig.node.json`) does not resolve. Keep them in step.
 */
const authOn = { authenticated: false, auth_enabled: true, role: null }
const loggedIn = { authenticated: true, auth_enabled: true, role: 'admin' }
const playerLoggedIn = { authenticated: true, auth_enabled: true, role: 'player' }

const LINKED_AT = '2026-11-07T15:00:00Z'
const meter = (key: string, state: 'working' | 'needs_repair', value: number | string | null = null) => ({
  key,
  state,
  value,
})
const consoleFirstQuest = {
  player: { id: 1, name: 'Sam', age: 9, comm_energy: 5, buddy_element: 'wind', onboarded_at: LINKED_AT },
  rank: 'Nieuwe wachter',
  guardians: ['fire', 'wind', 'ice', 'water'].map((element) => ({ element, status: 'offline', name: null })),
  meters: [
    meter('temperature', 'needs_repair'),
    meter('compass', 'needs_repair'),
    meter('battery', 'working', 87),
    meter('connection', 'working', 'weak'),
    meter('movement', 'working', 'active'),
    meter('location', 'needs_repair'),
    meter('light', 'needs_repair'),
    meter('microphone', 'needs_repair'),
    meter('camera', 'needs_repair'),
  ],
  quest: {
    id: 1,
    source: 'onboarding',
    quest_type: 'run_intervals',
    params: { runs: 3, seconds: 20 },
    instruction: 'Ren 3 keer kort, telkens 20 tellen. Neem alleen je communicator mee.',
    energy_reward: 30,
    status: 'open',
    created_at: LINKED_AT,
  },
  messages: [
    {
      id: 1,
      guardian_element: null,
      kind: 'text',
      template_key: 'onboarding_energy_low',
      text: 'Communicatie-energie laag! Laad op door buiten te rennen.',
      clarity: 100,
      read_at: null,
      created_at: LINKED_AT,
    },
  ],
  device: {
    device_id: 'comm-1',
    name: 'Communicator',
    online: true,
    last_seen_at: '2026-11-07T15:02:00Z',
    mode: 'low_energy',
  },
}
const consoleOnTheWay = {
  ...consoleFirstQuest,
  messages: consoleFirstQuest.messages.map((m) => ({ ...m, read_at: '2026-11-07T15:01:00Z' })),
}
const consoleWaiting = {
  ...consoleOnTheWay,
  meters: consoleFirstQuest.meters.map((m) => (m.key === 'connection' ? { ...m, value: 'none' } : m)),
  device: { ...consoleFirstQuest.device, online: false, last_seen_at: '2026-11-07T15:10:00Z' },
}
const consoleNotLinked = { status: 409, detail: 'Nog geen communicator gekoppeld' }
const playerMapReady = {
  base_label: 'Jouw basis',
  places: [
    { number: 1, name: 'De grote eik', kind: 'tree', distance_m: 26.0, direction: 'N' },
    { number: 2, name: 'Schuur', kind: 'shed', distance_m: 18.4, direction: 'E' },
    { number: 3, name: 'Sloot', kind: 'water', distance_m: 32.5, direction: 'S' },
  ],
  overzij_color: 5,
}
const playerMapNotReady = { status: 409, detail: 'De kaart is nog niet klaar' }

const API = '**/api/v1'
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR

type Answer = { status: number; body?: unknown }

interface Mocks {
  me?: unknown
  console?: Answer[]
  playerMap?: Answer
  playerLogin?: Answer[]
}

/** Mocks the API; `console` and `playerLogin` answer in turn (the last answer repeats). */
async function mockApi(page: Page, mocks: Mocks) {
  const calls = { playerLogin: [] as unknown[], read: [] as string[], console: 0 }
  const svg = await readFile(new URL('../src/test/fixtures/map.svg', import.meta.url), 'utf-8')
  const json = (route: Route, answer: Answer) =>
    route.fulfill({ status: answer.status, contentType: 'application/json', body: JSON.stringify(answer.body ?? null) })

  await blockExternal(page)
  await page.route(`${API}/**`, (route) => route.fulfill({ status: 404, body: '{}' }))
  await page.route(`${API}/auth/me`, (route) => json(route, { status: 200, body: mocks.me ?? playerLoggedIn }))
  await page.route(`${API}/console`, (route) => {
    const answers = mocks.console ?? [{ status: 200, body: consoleFirstQuest }]
    const answer = answers[Math.min(calls.console, answers.length - 1)]!
    calls.console += 1
    return json(route, answer)
  })
  await page.route(`${API}/messages/*/read`, (route) => {
    calls.read.push(route.request().url())
    return route.fulfill({ status: 204 })
  })
  await page.route(`${API}/player-map`, (route) =>
    json(route, mocks.playerMap ?? { status: 200, body: playerMapReady }),
  )
  await page.route(`${API}/play-area/map.svg`, (route) =>
    route.fulfill({ status: 200, contentType: 'image/svg+xml', body: svg }),
  )
  await page.route(`${API}/auth/player-login`, (route) => {
    calls.playerLogin.push(route.request().postDataJSON())
    const answers = mocks.playerLogin ?? [{ status: 204 }]
    const answer = answers[Math.min(calls.playerLogin.length - 1, answers.length - 1)]!
    return answer.status === 204 ? route.fulfill({ status: 204 }) : json(route, answer)
  })
  // The live signal: keep the socket open without a backend; tests send `{"type": "console"}` themselves.
  const sockets: WebSocketRoute[] = []
  await page.routeWebSocket(/\/api\/v1\/console\/stream$/, (ws) => {
    sockets.push(ws)
  })
  return { calls, sockets }
}

async function screenshot(page: Page, name: string): Promise<void> {
  if (!SCREENSHOT_DIR) return
  // Let dialog animations finish, so the screenshot shows the end state.
  await page.waitForTimeout(400)
  await page.screenshot({ path: `${SCREENSHOT_DIR}/${name}.png` })
}

async function typeCode(page: Page, code: string): Promise<void> {
  for (const digit of code) await page.getByTestId(`key-${digit}`).click()
}

test.use({ viewport: { width: 1180, height: 820 } })

test('#10 a wrong code shakes the boxes, the right code opens #2 with the alert', async ({ page }) => {
  const { calls } = await mockApi(page, {
    me: authOn,
    playerLogin: [{ status: 401, body: { detail: 'Wrong code' } }, { status: 204 }],
  })
  await page.goto('/c/comm-1')
  await expect(page.getByRole('heading', { name: 'Communicator gevonden' })).toBeVisible()
  await expect(page.getByTestId('connect-submit')).toBeDisabled()
  await typeCode(page, '37')
  await screenshot(page, '10-verbinden')
  await typeCode(page, '00')
  await page.getByTestId('connect-submit').click()
  await expect(page.getByTestId('code-boxes')).toHaveAttribute('data-shaking', 'true')
  await expect(page.getByTestId('code-box').first()).toHaveText('')
  await expect(page.getByTestId('connect-error')).toHaveCount(0)

  await typeCode(page, '3751')
  await page.getByTestId('connect-submit').click()
  await expect(page).toHaveURL(/\/$/)
  expect(calls.playerLogin).toEqual([
    { device_id: 'comm-1', code: '3700' },
    { device_id: 'comm-1', code: '3751' },
  ])
  await expect(page.getByTestId('quest-alert')).toBeVisible()
})

test('#10 an unknown communicator and too many attempts show the text of the table', async ({ page }) => {
  await mockApi(page, {
    me: authOn,
    playerLogin: [
      { status: 404, body: { detail: 'Unknown' } },
      { status: 429, body: { detail: 'Too many' } },
    ],
  })
  await page.goto('/c/onbekend')
  await typeCode(page, '1234')
  await page.getByTestId('connect-submit').click()
  await expect(page.getByTestId('connect-error')).toHaveText(
    'Deze communicator kennen we niet. Vraag het aan wie je communicator bewaart.',
  )
  await typeCode(page, '1234')
  await page.getByTestId('connect-submit').click()
  await expect(page.getByTestId('connect-error')).toHaveText('Wacht even en probeer het opnieuw')
})

test('#2 first quest: "Ik ga rennen!" closes the alert for this quest and marks the message read', async ({ page }) => {
  const { calls, sockets } = await mockApi(page, {
    console: [
      { status: 200, body: consoleFirstQuest },
      { status: 200, body: consoleOnTheWay },
    ],
  })
  await page.goto('/')
  const view = page.getByTestId('console-view')
  await expect(view).toHaveAttribute('data-state', 'first_quest')
  await expect(view).toHaveAttribute('data-socket-status', 'open')
  await expect(page.getByTestId('quest-alert')).toContainText('Energie laag!')
  await screenshot(page, '02-controle-eerste-opdracht')

  await page.getByTestId('quest-go').click()
  await expect(page.getByTestId('quest-alert')).toHaveCount(0)
  await expect(view).toHaveAttribute('data-state', 'on_the_way')
  await expect(page.getByTestId('console-on-the-way')).toHaveText('Neem je communicator mee naar buiten')
  expect(calls.read).toHaveLength(1)
  expect(calls.read[0]).toMatch(/\/messages\/1\/read$/)

  // A live signal fetches the console again; after a reload the alert stays closed.
  sockets[0]!.send(JSON.stringify({ type: 'console' }))
  await expect.poll(() => calls.console).toBeGreaterThan(1)
  await page.reload()
  await expect(view).toHaveAttribute('data-state', 'on_the_way')
  await expect(page.getByTestId('quest-alert')).toHaveCount(0)
  await screenshot(page, '02-controle-op-pad')
})

test('#2 waiting: the communicator is out of reach', async ({ page }) => {
  await mockApi(page, { console: [{ status: 200, body: consoleWaiting }] })
  await page.addInitScript(() => window.localStorage.setItem('questgame-quest-alert-1', 'closed'))
  await page.goto('/')
  await expect(page.getByTestId('console-view')).toHaveAttribute('data-state', 'waiting')
  await expect(page.getByTestId('console-waiting')).toContainText('Wachten op de communicator…')
  await screenshot(page, '02-controle-wachten')
})

test('#2 without a linked communicator (admin)', async ({ page }) => {
  await mockApi(page, {
    me: loggedIn,
    console: [{ status: consoleNotLinked.status, body: { detail: consoleNotLinked.detail } }],
  })
  await page.goto('/')
  await expect(page.getByTestId('console-not-linked')).toContainText('Nog geen communicator gekoppeld')
  await screenshot(page, '02-controle-niet-gekoppeld')
})

test('#11 the map with places; "Terug" goes to #2', async ({ page }) => {
  await mockApi(page, {})
  await page.goto('/kaart')
  await expect(page.getByTestId('player-map-places')).toContainText('De grote eik')
  await expect(page.getByTestId('player-map-places')).toContainText('26 m noord')
  await expect(page.getByTestId('player-map-base')).toContainText('Jouw basis')
  await screenshot(page, '11-kaart')
  await page.getByTestId('player-map-back').click()
  await expect(page).toHaveURL(/\/$/)
})

test('#11 without a play area: "De kaart is nog niet klaar."', async ({ page }) => {
  await mockApi(page, {
    playerMap: { status: playerMapNotReady.status, body: { detail: playerMapNotReady.detail } },
  })
  await page.goto('/kaart')
  await expect(page.getByTestId('player-map-not-ready')).toHaveText('De kaart is nog niet klaar.')
  await screenshot(page, '11-kaart-niet-klaar')
})

test('/start without a cookie: scan the QR code', async ({ page }) => {
  await mockApi(page, { me: authOn })
  await page.goto('/kaart')
  await expect(page).toHaveURL(/\/start$/)
  await expect(page.getByRole('heading', { name: 'Scan de QR-code op je communicator' })).toBeVisible()
  await screenshot(page, 'start')
})
