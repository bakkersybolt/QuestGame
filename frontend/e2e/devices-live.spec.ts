import { type APIRequestContext, expect, type Page, request, test } from '@playwright/test'

import { STATUS_MESSAGES } from '../src/composables/useApiError'

import { blockExternal, E2E_PASSWORD, login } from './support/mocks'
import { clearSimulator, type Simulator, startSimulator } from './support/simulator'

/**
 * #9 Apparaten with a real chain: browser → Vite → e2e backend → Mosquitto → simulator (`tools/simulate_device.py`).
 * The scenarios and the expected errors come from the sprint-4 build plan (fase 3, and the error table in fase 1).
 * Needs the local broker (`docker compose up -d mosquitto`); the simulator device is removed afterwards, with its
 * retained messages and its broker account.
 */
const DEVICE = 'e2e-sim'
const ONLINE_TIMEOUT = 30_000

let api: APIRequestContext
let simulator: Simulator | null = null

async function waitOnline(online = true): Promise<void> {
  await expect
    .poll(
      async () => {
        const response = await api.get(`devices/${DEVICE}`)
        return response.ok() && (await response.json()).online === online
      },
      { timeout: ONLINE_TIMEOUT, message: `simulator niet ${online ? 'online' : 'offline'}:\n${simulator?.output()}` },
    )
    .toBe(true)
}

async function restartSimulator(extra: string[] = []): Promise<void> {
  await simulator?.stop()
  simulator = startSimulator(DEVICE, extra)
  await waitOnline()
}

async function openDevice(page: Page, tab: 'overview' | 'live' = 'overview'): Promise<void> {
  await blockExternal(page)
  await login(page, E2E_PASSWORD, `/apparaten/${DEVICE}${tab === 'live' ? '?tab=live' : ''}`)
  await expect(page.locator('[data-socket-status="open"]')).toBeVisible()
}

test.describe.configure({ mode: 'serial' })

test.beforeAll(async ({ baseURL }) => {
  api = await request.newContext({ baseURL: `${baseURL}/api/v1/` })
  expect((await api.post('auth/login', { data: { password: E2E_PASSWORD } })).ok()).toBe(true)
  await restartSimulator()
})

test.afterAll(async () => {
  await simulator?.stop()
  await clearSimulator(DEVICE)
  await api.delete(`devices/${DEVICE}`)
  await api.dispose()
})

test('live: 5 Hz for 30 s fills the charts and stops by itself', async ({ page }) => {
  test.setTimeout(90_000)
  await openDevice(page, 'live')
  const panel = page.getByTestId('live-panel')
  await page.getByTestId('live-seconds-30').click()
  await page.getByTestId('live-rate-5').click()
  await page.getByTestId('live-start').click()
  await expect(panel).toHaveAttribute('data-live-state', 'running')

  for (const metric of ['heap', 'psram_free', 'rssi', 'chip_temp_c']) {
    await expect
      .poll(async () => Number(await page.getByTestId(`live-chart-${metric}`).getAttribute('data-points')))
      .toBeGreaterThanOrEqual(15)
  }
  // At least 3 messages per second (measured by the panel over the uptime of the controller)
  await expect
    .poll(async () => Number(await page.getByTestId('live-rate').getAttribute('data-rate')))
    .toBeGreaterThanOrEqual(3)

  await expect(panel).toHaveAttribute('data-live-state', 'stopped', { timeout: 40_000 })
  // The simulator stopped too: it logs this when its 30 s are over (shown on Overzicht)
  await page.getByTestId('tab-overview').click()
  await expect(page.getByTestId('logs')).toContainText('Live gestopt na 30 s', { timeout: 10_000 })
})

test('live: Stop ends the stream at once', async ({ page }) => {
  await openDevice(page, 'live')
  const panel = page.getByTestId('live-panel')
  await page.getByTestId('live-seconds-300').click()
  await page.getByTestId('live-start').click()
  await expect
    .poll(async () => Number(await page.getByTestId('live-chart-heap').getAttribute('data-points')))
    .toBeGreaterThan(0)
  await page.getByTestId('live-stop').click()
  await expect(panel).toHaveAttribute('data-live-state', 'stopped')
  await page.getByTestId('tab-overview').click()
  await expect(page.getByTestId('logs')).toContainText('Live gestopt')
})

test('ping shows a delay in ms', async ({ page }) => {
  await openDevice(page, 'live')
  await page.getByTestId('live-ping').click()
  await expect(page.getByTestId('live-pings').locator('li').first()).toHaveText(/^\d+ ms$/)
})

test('a rollback shows the warning on Overzicht', async ({ page }) => {
  await openDevice(page)
  await expect(page.getByTestId('rollback-warning')).toHaveCount(0)
  await restartSimulator(['--rollback'])
  // The info event of the new start arrives over the socket, without reloading
  await expect(page.getByTestId('rollback-warning')).toBeVisible()
  await expect(page.getByTestId('info-reset-reason')).toHaveText('Teruggezet na mislukte update')
  await restartSimulator()
  await expect(page.getByTestId('rollback-warning')).toHaveCount(0)
})

test.describe('errors (error table in the build plan, fase 1)', () => {
  // The frontend never shows the backend detail (useApiError): an unknown device gets the standard 404 text
  test('an unknown device: the page and a command say it does not exist (any more)', async ({ page }) => {
    await blockExternal(page)
    await login(page, E2E_PASSWORD, '/apparaten/bestaat-niet')
    await expect(page.getByTestId('load-error')).toContainText(STATUS_MESSAGES[404]!)

    // A device removed while its page is open: send the ping to an unknown id at the real backend
    await page.route(`**/api/v1/devices/${DEVICE}/commands`, (route) =>
      route.request().method() === 'POST'
        ? route.continue({ url: route.request().url().replace(`/devices/${DEVICE}/`, '/devices/bestaat-niet/') })
        : route.continue(),
    )
    await page.goto(`/apparaten/${DEVICE}?tab=live`)
    await expect(page.locator('[data-socket-status="open"]')).toBeVisible()
    await page.getByTestId('live-ping').click()
    await expect(page.getByText(`De ping kon niet worden verstuurd. ${STATUS_MESSAGES[404]}`)).toBeVisible()
  })

  test('live arguments outside the limits are refused with "Ongeldige instelling"', async ({ page }) => {
    for (const args of [{ seconds: 301 }, { rate_hz: 0 }]) {
      const response = await api.post(`devices/${DEVICE}/commands`, { data: { name: 'live', args } })
      expect(response.status(), JSON.stringify(args)).toBe(422)
    }
    // The panel only offers valid values: change the request on its way to the real backend
    await page.route(`**/api/v1/devices/${DEVICE}/commands`, async (route) => {
      const body = route.request().postDataJSON() as { name: string } | null
      if (body?.name !== 'live') return route.continue()
      await route.continue({ postData: JSON.stringify({ name: 'live', args: { seconds: 301, rate_hz: 5 } }) })
    })
    await openDevice(page, 'live')
    await page.getByTestId('live-start').click()
    await expect(page.getByText('Ongeldige instelling')).toBeVisible()
    await expect(page.getByTestId('live-panel')).toHaveAttribute('data-live-state', 'stopped')
  })
})
