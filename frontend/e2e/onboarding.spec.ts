import { type APIRequestContext, type Browser, expect, type Page, request, test } from '@playwright/test'

import { blockExternal, E2E_PASSWORD, login, mockTiles } from './support/mocks'
import { clearSimulator, type Simulator, startSimulator } from './support/simulator'

/**
 * Stroom D, step 1–5, with a real chain: browser → Vite → e2e backend → Mosquitto → simulator
 * (`tools/simulate_device.py`), as described in "Fase 3" of the sprint 5 build plan. The errors follow its error code
 * table: a wrong code is a 401 that shakes and empties the boxes, without text.
 *
 * Runs in its own Playwright project after the other specs (`playwright.config.ts`), because it draws a polygon and
 * `play-area*.spec.ts` start from an empty play area. Needs the local broker (`docker compose up -d mosquitto`); the
 * device is removed afterwards with its retained messages and broker account.
 *
 * The admin and the player each have their own browser context (cookie), like a parent's laptop and the child's tablet.
 */
const DEVICE = 'e2e-onboarding'
const CODE = '3751'
const WRONG_CODE = '0000'
const VOICE_LOG_IN = '🔊 Niet verbonden. Log in.'
const VOICE_LOW_ENERGY = '🔊 Verbonden. Energie laag.'
const SIM_TIMEOUT = 30_000

/** A square around the Meenscharweg fixture (`backend/tests/fixtures/playfield`), with two places inside. */
const BOUNDARY = {
  type: 'Polygon',
  coordinates: [
    [
      [5.863, 52.9846],
      [5.864, 52.9846],
      [5.864, 52.9854],
      [5.863, 52.9854],
      [5.863, 52.9846],
    ],
  ],
}
const PLACES = [
  { name: 'De grote eik', lat: 52.9852, lon: 5.8635, kind: 'tree' },
  { name: 'Schuur', lat: 52.9849, lon: 5.8638, kind: 'shed' },
]

let api: APIRequestContext
let simulator: Simulator | null = null

/** Waits until the simulator printed `text` after position `from` of its output (no fixed pauses). */
async function simulatorSays(text: string, from = 0): Promise<void> {
  await expect
    .poll(() => simulator?.output().slice(from).includes(text), {
      timeout: SIM_TIMEOUT,
      message: `simulator zei niet "${text}":\n${simulator?.output().slice(from)}`,
    })
    .toBe(true)
}

/** The device as the admin API sees it (`null` while it does not exist yet). */
async function device(): Promise<Record<string, unknown> | null> {
  const response = await api.get(`devices/${DEVICE}`)
  return response.ok() ? ((await response.json()) as Record<string, unknown>) : null
}

function outputMark(): number {
  return simulator?.output().length ?? 0
}

async function newPage(browser: Browser): Promise<Page> {
  const page = await (await browser.newContext({ viewport: { width: 1180, height: 820 } })).newPage()
  await blockExternal(page)
  await mockTiles(page)
  return page
}

async function typeCode(page: Page, code: string): Promise<void> {
  for (const digit of code) await page.getByTestId(`key-${digit}`).click()
}

test.describe.configure({ mode: 'serial' })

test.beforeAll(async ({ baseURL }) => {
  api = await request.newContext({ baseURL: `${baseURL}/api/v1/` })
  expect((await api.post('auth/login', { data: { password: E2E_PASSWORD } })).ok()).toBe(true)

  // The play area of #11: a polygon with an address (never shown to the player) and two places
  const area = await api.put('play-area', { data: { boundary: BOUNDARY, address: 'Teststraat 1, Testdorp' } })
  expect(area.ok(), await area.text()).toBe(true)
  for (const place of PLACES) expect((await api.post('play-area/places', { data: place })).status()).toBe(201)

  simulator = startSimulator(DEVICE)
  await expect
    .poll(device, {
      timeout: SIM_TIMEOUT,
      message: `simulator niet online:\n${simulator.output()}`,
    })
    .toMatchObject({ online: true, mode: 'unlinked', player_id: null })
})

test.afterAll(async () => {
  // Back to the start for a next run, also when a step failed halfway
  await api.post('player/reset-onboarding')
  await simulator?.stop()
  await clearSimulator(DEVICE)
  await api.delete(`devices/${DEVICE}`)
  await api.dispose()
})

test('stroom D: code, connect, first quest, on the way, map, and starting over', async ({ browser }) => {
  test.setTimeout(120_000)

  // 1. The communicator is switched on: red head and the voice
  await simulatorSays(VOICE_LOG_IN)

  // 2. The admin chooses the code on #9 (block Koppeling)
  const admin = await newPage(browser)
  await login(admin, E2E_PASSWORD, `/apparaten/${DEVICE}`)
  await expect(admin.getByTestId('link-no-code')).toBeVisible()
  await admin.getByTestId('link-code-input').fill(CODE)
  await admin.getByTestId('link-code-save').click()
  await expect(admin.getByTestId('link-code')).toHaveText(CODE)
  await expect(admin.getByTestId('link-player')).toHaveText('Nog niemand')
  await expect(admin.getByTestId('link-mode')).toContainText('Rood: niet verbonden')

  // 3. The child scans the QR code: #10 without a cookie
  const player = await newPage(browser)
  await player.goto(`/c/${DEVICE}`)
  await expect(player.getByRole('heading', { name: 'Communicator gevonden' })).toBeVisible()

  // A wrong code: 401, the boxes shake and are empty again, no text
  await typeCode(player, WRONG_CODE)
  const wrong = player.waitForResponse((r) => r.url().endsWith('/auth/player-login'))
  await player.getByTestId('connect-submit').click()
  expect((await wrong).status()).toBe(401)
  await expect(player.getByTestId('code-boxes')).toHaveAttribute('data-shaking', 'true')
  for (const box of await player.getByTestId('code-box').all()) await expect(box).toHaveText('')
  await expect(player.getByTestId('connect-error')).toHaveCount(0)

  // The right code: linked, on to #2
  const beforeLink = outputMark()
  await typeCode(player, CODE)
  await player.getByTestId('connect-submit').click()
  await expect(player).toHaveURL(/\/$/)

  // 4. #2 right after linking: 5%, four offline guardians and the alert with the first quest
  const view = player.getByTestId('console-view')
  await expect(view).toHaveAttribute('data-state', 'first_quest')
  await expect(view).toHaveAttribute('data-socket-status', 'open')
  await expect(player.getByTestId('energy-percent')).toHaveText('5%')
  for (const element of ['fire', 'wind', 'ice', 'water']) {
    await expect(player.getByTestId(`guardian-${element}`)).toHaveAttribute('data-status', 'offline')
  }
  await expect(player.getByTestId('quest-alert')).toContainText('Energie laag!')
  await expect(player.getByTestId('quest-instruction')).toContainText('Ren 3 keer kort, telkens 20 tellen.')

  // The communicator follows: grey head and the voice, once
  await simulatorSays('mode=low_energy (was unlinked)', beforeLink)
  await simulatorSays(VOICE_LOW_ENERGY, beforeLink)

  // 5. "Ik ga rennen!": the alert closes, state "op pad"
  await player.getByTestId('quest-go').click()
  await expect(player.getByTestId('quest-alert')).toHaveCount(0)
  await expect(view).toHaveAttribute('data-state', 'on_the_way')
  await expect(player.getByTestId('console-on-the-way')).toHaveText('Neem je communicator mee naar buiten')

  // #11 Kaart: the places, no address
  await player.getByTestId('console-map-link').click()
  const map = player.getByTestId('player-map-view')
  await expect(map).toHaveAttribute('data-state', 'ready')
  const places = player.getByTestId('player-map-places')
  for (const { name } of PLACES) await expect(places).toContainText(name)
  await expect(player.getByTestId('player-map-image')).toBeVisible()
  await expect(map).not.toContainText('Teststraat')

  // The admin sees the link on #9
  await admin.reload()
  await expect(admin.getByTestId('link-mode')).toContainText('Grijs: energie laag')
  await expect(admin.getByTestId('link-player')).not.toHaveText('Nog niemand')

  // 6. The admin starts the onboarding over (#8): unlinked, red head and the voice again
  await player.getByTestId('player-map-back').click()
  await expect(view).toHaveAttribute('data-socket-status', 'open')
  const beforeReset = outputMark()
  await admin.goto('/instellingen')
  await admin.getByTestId('reset-onboarding').click()
  await admin.getByTestId('reset-onboarding-confirm').click()
  await expect(admin.getByText('De onboarding begint opnieuw.')).toBeVisible()

  await simulatorSays('mode=unlinked (was low_energy)', beforeReset)
  await simulatorSays(VOICE_LOG_IN, beforeReset)
  // The open #2 of the player hears it over /console/stream: no communicator linked any more
  await expect(view).toHaveAttribute('data-state', 'not_linked')
  expect(await device()).toMatchObject({ mode: 'unlinked', player_id: null, login_code: CODE })
})
