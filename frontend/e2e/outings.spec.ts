import { mkdirSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { type APIRequestContext, type Browser, expect, type Page, request, test } from '@playwright/test'

import { blockExternal, E2E_PASSWORD, login } from './support/mocks'
import { clearSimulator, runScenario } from './support/simulator'

/**
 * Sprint 6, "Fase 3 – Integratie", e2e steps 1–5 with a real chain: browser → Vite → e2e backend → Mosquitto →
 * simulator (`tools/simulate_device.py --scenario … --speed 0 --exit-when-done`). The communicator sends its log after
 * coming home; the backend cuts the outings, evaluates them and raises the energy. The errors follow the error code
 * table in "Fase 1" of the sprint 6 build plan.
 *
 * Runs in the Playwright project `flows`, after `compass.spec.ts` and before `onboarding.spec.ts` (that one is in the
 * project `flows-last`, see `playwright.config.ts`): it links the one player, and resets the onboarding afterwards.
 * The outings stay (a reset keeps them), but this spec only looks at its own device.
 *
 * `SCREENSHOT_DIR=<map> npm run test:e2e -- outings` saves #2, #6 and #7 at 390 and 1280 px, light and dark.
 */
const DEVICE = 'e2e-outings'
const CODE = '4828'
const LOG_STORE = join(tmpdir(), `questgame-e2e-outings-${process.pid}.json`)
const SCREENSHOT_DIR = process.env.SCREENSHOT_DIR
const LIVE_TIMEOUT = 15_000

let admin: APIRequestContext

interface ConsoleBody {
  player: { comm_energy: number; buddy_element: string | null }
  guardians: { element: string; name: string | null }[]
  quest: { id: number; source: string; instruction: string } | null
}

interface OutingListBody {
  items: { id: number; status: string; run_count: number | null }[]
  total: number
}

async function consoleNow(): Promise<ConsoleBody> {
  const response = await admin.get('console')
  expect(response.status(), await response.text()).toBe(200)
  return (await response.json()) as ConsoleBody
}

async function outingsOfDevice(): Promise<OutingListBody> {
  const response = await admin.get(`outings?device=${DEVICE}`)
  expect(response.status(), await response.text()).toBe(200)
  return (await response.json()) as OutingListBody
}

async function newPage(browser: Browser): Promise<Page> {
  const page = await (await browser.newContext({ viewport: { width: 1180, height: 820 } })).newPage()
  await blockExternal(page)
  return page
}

async function typeCode(page: Page, code: string): Promise<void> {
  for (const digit of code) await page.getByTestId(`key-${digit}`).click()
}

/** With SCREENSHOT_DIR: the page at 390 and 1280 px wide, in the light and the dark theme (`<name>-<width>-<theme>`). */
async function screenshots(page: Page, name: string): Promise<void> {
  if (!SCREENSHOT_DIR) return
  mkdirSync(SCREENSHOT_DIR, { recursive: true })
  const original = page.viewportSize()
  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 900 })
    for (const theme of ['light', 'dark']) {
      await page.evaluate((dark) => {
        localStorage.setItem('questgame-theme', dark ? 'dark' : 'light')
        document.documentElement.classList.toggle('dark', dark)
      }, theme === 'dark')
      await page.waitForTimeout(300)
      await page.screenshot({ path: `${SCREENSHOT_DIR}/${name}-${width}-${theme}.png`, fullPage: true })
    }
  }
  if (original) await page.setViewportSize(original)
  await page.evaluate(() => document.documentElement.classList.toggle('dark', true))
}

test.describe.configure({ mode: 'serial' })

test.beforeAll(async ({ baseURL }) => {
  admin = await request.newContext({ baseURL: `${baseURL}/api/v1/` })
  expect((await admin.post('auth/login', { data: { password: E2E_PASSWORD } })).ok()).toBe(true)
  await admin.delete(`devices/${DEVICE}`)
  const created = await admin.post('devices', { data: { name: 'E2E-rondjes', device_id: DEVICE } })
  expect(created.status(), await created.text()).toBe(201)
  expect((await admin.put(`devices/${DEVICE}/login-code`, { data: { login_code: CODE } })).ok()).toBe(true)
})

test.afterAll(async () => {
  // Back to the start for the next spec and run, also when a step failed halfway
  await admin.post('player/reset-onboarding')
  await clearSimulator(DEVICE)
  await admin.delete(`devices/${DEVICE}`)
  rmSync(LOG_STORE, { force: true })
  await admin.dispose()
})

test('stroom D: partly done, first contact and the series; #6 and #7 show the outings', async ({ browser }) => {
  test.setTimeout(120_000)

  // 1. Linking through #10 → #2 with the first quest
  const player = await newPage(browser)
  await player.goto(`/c/${DEVICE}`)
  await typeCode(player, CODE)
  await player.getByTestId('connect-submit').click()
  await expect(player).toHaveURL(/\/$/)
  const view = player.getByTestId('console-view')
  await expect(view).toHaveAttribute('data-state', 'first_quest')
  await expect(view).toHaveAttribute('data-socket-status', 'open')
  await expect(player.getByTestId('energy-percent')).toHaveText('5%')

  // 2. An outing with 2 of the 3 runs: #2 "Deels gehaald" with the follow-up and 25%, live over /console/stream
  await runScenario(DEVICE, { scenario: 'partial', logStore: LOG_STORE, clearLog: true })
  await expect(view).toHaveAttribute('data-state', 'partial', { timeout: LIVE_TIMEOUT })
  await expect(player.getByTestId('energy-percent')).toHaveText('25%')
  await expect(player.getByTestId('quest-alert')).toContainText('Deels gehaald!')
  await expect(player.getByTestId('quest-instruction')).toContainText('Nog 1 keer rennen!')
  await screenshots(player, 'console-partial')

  // #6 shows the outing, #7 shows 2 of 3 runs
  const page = await newPage(browser)
  await login(page, E2E_PASSWORD, `/rondjes?device=${DEVICE}`)
  const [partial] = (await outingsOfDevice()).items
  expect(partial).toMatchObject({ status: 'evaluated', run_count: 3 })
  const row = page.getByTestId(`outing-row-${partial!.id}`)
  await expect(row).toHaveAttribute('data-status', 'evaluated')
  await expect(row.getByTestId('outing-result')).toHaveText('Deels (67%)')
  await row.click()
  await expect(page).toHaveURL(new RegExp(`/rondjes/${partial!.id}$`))
  await expect(page.getByTestId('outing-status')).toHaveText('Berekend')
  await expect(page.getByTestId('outing-energy')).toHaveText('+20%')
  const requirements = page.getByTestId('outing-requirements')
  await expect(requirements).toContainText('Renstukken')
  await expect(requirements).toContainText('3')
  await expect(requirements).toContainText('2')
  await expect(page.getByTestId('outing-no-weather')).toBeVisible()
  await expect(page.getByTestId('outing-timeline')).toBeVisible()
  await screenshots(page, 'outing-partial')

  // 3. An outing with 1 run: 35%, the first contact (the buddy revealed, the half message with ▒) on #2
  await runScenario(DEVICE, { scenario: 'first_contact_series', step: 2, logStore: LOG_STORE })
  await expect(view).toHaveAttribute('data-state', 'first_contact', { timeout: LIVE_TIMEOUT })
  await expect(player.getByTestId('energy-percent')).toHaveText('35%')
  const data = await consoleNow()
  const buddy = data.guardians.find((g) => g.element === data.player.buddy_element)
  expect(buddy?.name).toBeTruthy()
  await expect(player.getByTestId('console-continue')).toBeVisible({ timeout: LIVE_TIMEOUT })
  await expect(player.getByTestId(`guardian-${buddy!.element}`)).toContainText(buddy!.name!)
  await expect(player.getByTestId('console-messages')).toContainText('▒')
  await screenshots(player, 'console-first-contact')

  // "Verder opladen": the first step of the series
  await player.getByTestId('console-continue').click()
  await expect(view).toHaveAttribute('data-state', 'charging')
  await expect(player.getByTestId('quest-alert')).toContainText('Opdracht 1 van 3')
  await expect(player.getByTestId('quest-instruction')).toContainText('Blijf 10 minuten buiten.')
  await screenshots(player, 'console-charging')

  // #6 now has two outings, the newest on top
  await page.getByTestId('outing-back').click()
  await expect(page.getByTestId('outings-table').locator('[data-testid^="outing-row-"]')).toHaveCount(2)
  await expect(page.getByTestId('outings-table').locator('[data-testid^="outing-row-"]').first()).toContainText(
    'Gehaald',
  )
  await screenshots(page, 'outings')
})

test('4. "Opnieuw berekenen" on #7 does not change the energy', async ({ page }) => {
  const before = (await consoleNow()).player.comm_energy
  const [, partial] = (await outingsOfDevice()).items
  await login(page, E2E_PASSWORD, `/rondjes/${partial!.id}`)
  await expect(page.getByTestId('outing-energy')).toHaveText('+20%')
  const answer = page.waitForResponse((r) => r.url().endsWith(`/outings/${partial!.id}/evaluate`))
  await page.getByTestId('outing-evaluate').click()
  expect((await answer).status()).toBe(200)
  await expect(page.getByText('Opnieuw berekend')).toBeVisible()
  await expect(page.getByTestId('outing-energy')).toHaveText('+20%')
  expect((await consoleNow()).player.comm_energy).toBe(before)
})

test('5. an outing that is still coming in: no recalculation (409), then it continues after a dropped connection', async ({
  browser,
}) => {
  test.setTimeout(90_000)
  const player = await newPage(browser)
  // Logged in as admin: GET /console works for the admin too
  await login(player, E2E_PASSWORD, '/rondjes')
  await expect(player.getByTestId('outings-view')).toBeVisible()
  await player.goto('/')
  const view = player.getByTestId('console-view')
  await expect(view).toHaveAttribute('data-socket-status', 'open')

  // 15 of the 28 chunks of the afternoon (10 minutes inside, then outside): the outing has begun, nothing closes it
  const output = await runScenario(DEVICE, { scenario: 'full', dropAfter: 15, logStore: LOG_STORE, clearLog: true })
  expect(output).toContain('Verbinding verbroken na 15 stukken')
  // The scenario puts its log in the past (it ends now), so this outing is not necessarily the newest on #6
  const receiving = (await outingsOfDevice()).items.find((item) => item.status === 'receiving')
  if (!receiving) throw new Error(`geen rondje met receiving:\n${output}`)
  await expect(view).toHaveAttribute('data-state', 'receiving', { timeout: LIVE_TIMEOUT })
  await expect(player.getByTestId('console-waiting')).toContainText('Log komt binnen')
  await screenshots(player, 'console-receiving')

  // #7: "Stukken komen binnen (N ontvangen)" and the button is off; the API answers 409
  const page = await newPage(browser)
  await login(page, E2E_PASSWORD, `/rondjes/${receiving.id}`)
  await expect(page.getByTestId('outing-receiving')).toContainText(/Stukken komen binnen \(\d+ ontvangen\)/)
  await expect(page.getByTestId('outing-evaluate')).toBeDisabled()
  expect((await admin.post(`outings/${receiving.id}/evaluate`)).status()).toBe(409)
  await screenshots(page, 'outing-receiving')

  // The toast of the 409 (the button is off, so ask from #7 of a finished outing and send it to this one)
  const finished = (await outingsOfDevice()).items.find((item) => item.status === 'evaluated')!
  const other = await newPage(browser)
  await login(other, E2E_PASSWORD, `/rondjes/${finished.id}`)
  await other.route(`**/api/v1/outings/${finished.id}/evaluate`, (route) =>
    route.continue({ url: route.request().url().replace(`/outings/${finished.id}/`, `/outings/${receiving.id}/`) }),
  )
  await other.getByTestId('outing-evaluate').click()
  await expect(other.getByText('Dit rondje loopt nog. Wacht tot alle stukken binnen zijn.')).toBeVisible()

  // The next start sends the rest from the log store: #7 follows live until the outing is evaluated
  await expect(page.getByTestId('outing-view')).toHaveAttribute('data-socket-status', 'open')
  await runScenario(DEVICE, { logStore: LOG_STORE })
  await expect(page.getByTestId('outing-status')).toHaveText('Berekend', { timeout: LIVE_TIMEOUT })
  await expect(page.getByTestId('outing-receiving')).toHaveCount(0)
  await expect(page.getByTestId('outing-evaluate')).toBeEnabled()
  const done = (await outingsOfDevice()).items.find((item) => item.id === receiving.id)
  expect(done).toMatchObject({ status: 'evaluated', run_count: 3 })
  await expect(view).not.toHaveAttribute('data-state', 'receiving', { timeout: LIVE_TIMEOUT })
})

test.describe('errors (error code table in "Fase 1" of the sprint 6 build plan)', () => {
  test('#7 of an outing that does not exist: "Dit rondje bestaat niet meer." with a way back', async ({ page }) => {
    await login(page, E2E_PASSWORD, '/rondjes/999999')
    await expect(page.getByTestId('outing-not-found')).toContainText('Dit rondje bestaat niet meer.')
    await page.getByRole('link', { name: 'Terug naar Rondjes' }).click()
    await expect(page).toHaveURL(/\/rondjes$/)
  })

  test('the API: 404 for a missing outing, 422 above the limit, 403 for the player', async ({ baseURL }) => {
    expect((await admin.get('outings/999999')).status()).toBe(404)
    expect((await admin.post('outings/999999/evaluate')).status()).toBe(404)
    expect((await admin.get('outings?limit=101')).status()).toBe(422)
    expect((await admin.get('outings?offset=-1')).status()).toBe(422)
    const player = await request.newContext({ baseURL: `${baseURL}/api/v1/` })
    const linked = await player.post('auth/player-login', { data: { device_id: DEVICE, code: CODE } })
    expect(linked.status(), await linked.text()).toBe(204)
    expect((await player.get('outings')).status()).toBe(403)
    expect((await player.get('outings/1')).status()).toBe(403)
    expect((await player.post('outings/1/evaluate')).status()).toBe(403)
    await player.dispose()
  })
})
