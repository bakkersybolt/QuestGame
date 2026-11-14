import { rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { type APIRequestContext, expect, request, test } from '@playwright/test'

import { blockExternal, E2E_PASSWORD, login } from './support/mocks'
import { clearSimulator, runScenario } from './support/simulator'

/**
 * Sprint 6b, "Fase 3 – Integratie": #12 Metingen end to end. Browser → Vite → e2e backend → Mosquitto → simulator
 * (`--scenario full`, the afternoon with an outing and runs). The chart is SVG; the test reads what it draws from the
 * data attributes of `timeline-chart` (`data-outings` = `<id>:<status>:v<version>`, `data-runs`, `data-energy`).
 * The errors follow the error code table in "Fase 1" of the sprint 6b build plan.
 *
 * Runs in the Playwright project `flows-last` (after `outings.spec.ts`, before `onboarding.spec.ts`): it links the one player and saves game settings.
 * Afterwards the onboarding is reset and a version with the default values is saved, so `onboarding.spec.ts` starts
 * with the defaults.
 */
const DEVICE = 'e2e-metrics'
const CODE = '4829'
const LOG_STORE = join(tmpdir(), `questgame-e2e-metrics-${process.pid}.json`)
const LIVE_TIMEOUT = 15_000

let admin: APIRequestContext

/** The newest outing of this spec's device (earlier flow specs leave their outings in the same timeline). */
async function newestOutingId(): Promise<number> {
  const response = await admin.get(`outings?device=${DEVICE}`)
  expect(response.status(), await response.text()).toBe(200)
  const { items } = (await response.json()) as { items: { id: number }[] }
  expect(items.length).toBeGreaterThan(0)
  return items[0]!.id
}

async function commEnergy(): Promise<number> {
  const response = await admin.get('console')
  expect(response.status(), await response.text()).toBe(200)
  return ((await response.json()) as { player: { comm_energy: number } }).player.comm_energy
}

test.describe.configure({ mode: 'serial' })

test.beforeAll(async ({ baseURL }) => {
  admin = await request.newContext({ baseURL: `${baseURL}/api/v1/` })
  expect((await admin.post('auth/login', { data: { password: E2E_PASSWORD } })).ok()).toBe(true)
  await admin.delete(`devices/${DEVICE}`)
  const created = await admin.post('devices', { data: { name: 'E2E-metingen', device_id: DEVICE } })
  expect(created.status(), await created.text()).toBe(201)
  expect((await admin.put(`devices/${DEVICE}/login-code`, { data: { login_code: CODE } })).ok()).toBe(true)
  // The player logs in with the code: that links the device (the timeline then picks it) and opens the first quest
  const player = await request.newContext({ baseURL: `${baseURL}/api/v1/` })
  const linked = await player.post('auth/player-login', { data: { device_id: DEVICE, code: CODE } })
  expect(linked.status(), await linked.text()).toBe(204)
  await player.dispose()
})

test.afterAll(async () => {
  await admin.put('settings/game', { data: { values: {}, note: 'e2e: terug naar de standaardwaarden' } })
  await admin.post('player/reset-onboarding')
  await clearSimulator(DEVICE)
  await admin.delete(`devices/${DEVICE}`)
  rmSync(LOG_STORE, { force: true })
  await admin.dispose()
})

test('the simulator plays an afternoon: #12 shows the outing, the runs and the energy step, live', async ({ page }) => {
  test.setTimeout(90_000)
  await blockExternal(page)
  await login(page, E2E_PASSWORD, '/metingen')
  await expect(page.getByTestId('metrics-view')).toHaveAttribute('data-socket-status', 'open')
  await expect(page.getByTestId('now-tiles')).toBeVisible()

  await runScenario(DEVICE, { scenario: 'full', logStore: LOG_STORE, clearLog: true })

  // Live: without a reload the timeline gets the evaluated outing, the counting runs and the energy step
  const chart = page.getByTestId('timeline-chart')
  const outingId = await newestOutingId()
  await expect(chart).toHaveAttribute('data-outings', new RegExp(`(^|,)${outingId}:evaluated:v\\d+(,|$)`), {
    timeout: LIVE_TIMEOUT,
  })
  // The afternoon has 3 counting runs; outings of earlier flow specs may add more
  expect(Number(await chart.getAttribute('data-runs'))).toBeGreaterThanOrEqual(3)
  const energy = (await chart.getAttribute('data-energy'))!.split(',').map(Number)
  expect(energy.length).toBeGreaterThanOrEqual(2)
  expect(energy.at(-1)).toBeGreaterThan(energy[0]!)
  await expect(page.getByTestId('now-energy-value')).toContainText(`${await commEnergy()}%`)
})

test('tab Instellingen: try a wifi limit, save it for all outings; the energy stays the same', async ({ page }) => {
  test.setTimeout(60_000)
  const energyBefore = await commEnergy()
  await blockExternal(page)
  await login(page, E2E_PASSWORD, '/metingen?tab=instellingen')
  const wifi = page.getByTestId('setting-wifi_weak_dbm')
  await expect(wifi).toHaveValue('-80')
  await wifi.fill('-75')

  // "Proberen": the outing with old → new, nothing saved
  await page.getByTestId('preview-button').click()
  const rows = page.getByTestId('preview-row')
  await expect(rows.first()).toBeVisible({ timeout: LIVE_TIMEOUT })
  await expect(rows.first()).toContainText('→')

  // "Opslaan" with "Ook alle bestaande rondjes"
  await page.getByTestId('settings-note').fill('e2e: wifi-grens naar -75')
  await page.getByTestId('recalculate-all').check()
  await page.getByTestId('save-button').click()
  await expect(page.getByText(/Versie \d+ opgeslagen\. \d+ rondje\(s\) opnieuw berekend/)).toBeVisible()
  const active = ((await (await admin.get('settings/game')).json()) as { version: number }).version
  expect(active).toBeGreaterThan(0)
  await expect(page.getByTestId('active-version')).toContainText(String(active))

  // The outings now carry the new version; the energy did not change
  await page.goto('/metingen')
  const outingId = await newestOutingId()
  await expect(page.getByTestId('timeline-chart')).toHaveAttribute(
    'data-outings',
    new RegExp(`(^|,)${outingId}:evaluated:v${active}(,|$)`),
  )
  expect(await commEnergy()).toBe(energyBefore)
})

test('a value out of range fails as the error code table says (422 per key, the range text)', async ({ page }) => {
  // The API: 422 with loc ["body", "values", "wifi_weak_dbm"]
  const response = await admin.put('settings/game', { data: { values: { wifi_weak_dbm: 10 } } })
  expect(response.status()).toBe(422)
  const body = (await response.json()) as { detail: { loc: (string | number)[] }[] }
  expect(body.detail.map((d) => d.loc)).toContainEqual(['body', 'values', 'wifi_weak_dbm'])

  // The screen: the field error with the range of the definition, nothing saved
  const versionBefore = ((await (await admin.get('settings/game')).json()) as { version: number }).version
  await blockExternal(page)
  await login(page, E2E_PASSWORD, '/metingen?tab=instellingen')
  await page.getByTestId('setting-wifi_weak_dbm').fill('10')
  await page.getByTestId('save-button').click()
  await expect(page.getByText('Kies een waarde van -100 tot -40 dBm.')).toBeVisible()
  const versionAfter = ((await (await admin.get('settings/game')).json()) as { version: number }).version
  expect(versionAfter).toBe(versionBefore)
})
