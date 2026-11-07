import { type APIRequestContext, expect, type Page, request, test } from '@playwright/test'

import { blockExternal, E2E_PASSWORD, login } from './support/mocks'
import { clearSimulator, type Simulator, startSimulator } from './support/simulator'

/**
 * #9 Apparaten, card Kompas (sprint 5b) with a real chain: browser → Vite → e2e backend → Mosquitto → simulator
 * (`tools/simulate_device.py`), as described in "Fase 3" of the sprint 5b build plan. The errors follow the error
 * code table in "Stand na fase 1": the frontend shows its own Dutch texts, never the backend `detail`.
 *
 * Runs in the Playwright project `flows` (after the other specs): it draws a polygon and links the one player, which
 * `play-area*.spec.ts` and `onboarding.spec.ts` expect to be absent. Afterwards the onboarding is reset, its own place
 * is deleted and the device is removed with its retained messages and broker account.
 */
const DEVICE = 'e2e-compass'
const CODE = '4826'
const PLACE = { name: 'E2E-vijver', lat: 52.985, lon: 5.8636, kind: 'water' }
const RADIUS_M = 15
const SIM_TIMEOUT = 30_000

/** A square around the Meenscharweg fixture (`backend/tests/fixtures/playfield`), the same as `onboarding.spec.ts`. */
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

let admin: APIRequestContext
let player: APIRequestContext
let simulator: Simulator | null = null
let placeId = 0

/** Waits until the simulator printed `text` after position `from` of its output (no fixed pauses). */
async function simulatorSays(text: string, from = 0): Promise<void> {
  await expect
    .poll(() => simulator?.output().slice(from).includes(text), {
      timeout: SIM_TIMEOUT,
      message: `simulator zei niet "${text}":\n${simulator?.output().slice(from)}`,
    })
    .toBe(true)
}

function outputMark(): number {
  return simulator?.output().length ?? 0
}

/** The player logs in with the code of the communicator: the first login links it (stroom D). */
async function linkPlayer(): Promise<void> {
  const response = await player.post('auth/player-login', { data: { device_id: DEVICE, code: CODE } })
  expect(response.status(), await response.text()).toBe(204)
}

async function openCard(page: Page): Promise<void> {
  await blockExternal(page)
  await login(page, E2E_PASSWORD, `/apparaten/${DEVICE}`)
  await expect(page.locator('[data-socket-status="open"]')).toBeVisible()
  await expect(page.getByTestId('device-compass')).toBeVisible()
}

async function chooseMode(page: Page, mode: 'off' | 'north' | 'quest'): Promise<void> {
  await page.getByTestId('compass-mode').click()
  await page.getByTestId(`compass-mode-${mode}`).click()
}

async function choosePlace(page: Page): Promise<void> {
  await page.getByTestId('test-quest-place').click()
  await page.getByRole('option', { name: PLACE.name }).click()
}

/** The distance on the card in meters, or null while it shows "–". */
async function shownDistance(page: Page): Promise<number | null> {
  const text = (await page.getByTestId('compass-distance').textContent()) ?? ''
  const match = /(\d+) m/.exec(text)
  return match ? Number(match[1]) : null
}

test.describe.configure({ mode: 'serial' })

test.beforeAll(async ({ baseURL }) => {
  admin = await request.newContext({ baseURL: `${baseURL}/api/v1/` })
  player = await request.newContext({ baseURL: `${baseURL}/api/v1/` })
  expect((await admin.post('auth/login', { data: { password: E2E_PASSWORD } })).ok()).toBe(true)

  const area = await admin.put('play-area', { data: { boundary: BOUNDARY } })
  expect(area.ok(), await area.text()).toBe(true)
  const place = await admin.post('play-area/places', { data: PLACE })
  expect(place.status(), await place.text()).toBe(201)
  placeId = ((await place.json()) as { id: number }).id

  // Telemetry every 2 s: the fake distance goes 60 → 0 m in steps of 5, slow enough to see it shrink
  simulator = startSimulator(DEVICE, ['--interval', '2'])
  await expect
    .poll(
      async () => {
        const response = await admin.get(`devices/${DEVICE}`)
        return response.ok() && ((await response.json()) as { online: boolean }).online
      },
      { timeout: SIM_TIMEOUT, message: `simulator niet online:\n${simulator.output()}` },
    )
    .toBe(true)
  expect((await admin.put(`devices/${DEVICE}/login-code`, { data: { login_code: CODE } })).ok()).toBe(true)
  await linkPlayer()
})

test.afterAll(async () => {
  // Back to the start for the next spec and run, also when a step failed halfway
  await admin.delete('player/test-quest')
  await admin.post('player/reset-onboarding')
  await simulator?.stop()
  await clearSimulator(DEVICE)
  await admin.delete(`devices/${DEVICE}`)
  if (placeId) await admin.delete(`play-area/places/${placeId}`)
  await player.dispose()
  await admin.dispose()
})

test('compass: north, a test quest to a place with a shrinking distance, and stopping it', async ({ page }) => {
  test.setTimeout(90_000)
  await openCard(page)

  // Stand "Noorden": the communicator gets the retained compass
  let mark = outputMark()
  await chooseMode(page, 'north')
  await expect(page.getByTestId('compass-mode')).toContainText('Noorden')
  await simulatorSays('kompas: noorden', mark)

  // Stand "Doel van de opdracht" without a quest to a place: off on the device, no target on the card
  mark = outputMark()
  await chooseMode(page, 'quest')
  await expect(page.getByTestId('compass-mode')).toContainText('Doel van de opdracht')
  await expect(page.getByTestId('compass-no-target')).toHaveText('Geen opdracht met een doel')
  await simulatorSays('kompas: uit', mark)

  // A test quest to the place: the card shows the target, the simulator logs it
  mark = outputMark()
  await choosePlace(page)
  await page.getByTestId('test-quest-radius').fill(String(RADIUS_M))
  await page.getByTestId('test-quest-give').click()
  await expect(page.getByTestId('compass-target')).toHaveText(`Wijst naar: ${PLACE.name} (straal ${RADIUS_M} m)`)
  await simulatorSays(`kompas: doel ${RADIUS_M} m straal`, mark)

  // The distance from the telemetry appears and shrinks (over the device socket, without reloading)
  await expect.poll(() => shownDistance(page), { timeout: SIM_TIMEOUT }).not.toBeNull()
  const first = (await shownDistance(page)) ?? 0
  expect(first).toBeGreaterThan(0)
  await expect.poll(() => shownDistance(page), { timeout: SIM_TIMEOUT }).toBeLessThan(first)
  await expect(page.getByTestId('compass-heading')).toHaveText(/^\d+°$/)

  // The player sees the test quest as the open quest
  const quest = (await (await player.get('console')).json()) as { quest: { instruction: string } | null }
  expect(quest.quest?.instruction).toBe(`Ga naar ${PLACE.name}. Volg het licht van je communicator.`)

  // Stop: the device gets `off`, the card has no target any more
  mark = outputMark()
  await page.getByTestId('test-quest-stop').click()
  await expect(page.getByTestId('compass-no-target')).toBeVisible()
  await simulatorSays('kompas: uit', mark)
})

test('calibrating sends calibrate_compass for 20 s', async ({ page }) => {
  await openCard(page)
  const mark = outputMark()
  await page.getByTestId('compass-calibrate').click()
  await simulatorSays('Kalibratie gestart: 20 s rondjes en achtjes', mark)
  await expect(page.getByTestId('logs')).toContainText('Kalibratie gestart')
})

test('aligning the ring: start, then Vastleggen; the simulator logs both', async ({ page }) => {
  await openCard(page)
  let mark = outputMark()
  await page.getByTestId('compass-align-start').click()
  await expect(page.getByTestId('compass-align-instruction')).toContainText('Druk dan op Vastleggen.')
  await simulatorSays('Uitlijnen gestart', mark)
  mark = outputMark()
  await page.getByTestId('compass-align-confirm').click()
  await simulatorSays('Ring uitgelijnd', mark)
  await expect(page.getByTestId('compass-align-start')).toBeVisible()
  await expect(page.getByTestId('logs')).toContainText('Ring uitgelijnd')
})

test.describe('errors (error code table in "Stand na fase 1" of the sprint 5b build plan)', () => {
  test('a place that is gone: "Deze plek bestaat niet meer."', async ({ page }) => {
    await openCard(page)
    // The list only offers existing places: change the request on its way to the real backend
    await page.route('**/api/v1/player/test-quest', (route) =>
      route.request().method() === 'POST'
        ? route.continue({ postData: JSON.stringify({ place_id: 999_999, radius_m: 10 }) })
        : route.continue(),
    )
    await choosePlace(page)
    await page.getByTestId('test-quest-give').click()
    await expect(page.getByTestId('test-quest-error')).toHaveText('Deze plek bestaat niet meer.')
  })

  test('no communicator linked: "Er is geen communicator gekoppeld." and the form is disabled', async ({ page }) => {
    await openCard(page)
    // Unlinked while the page is open: the card still offers the test quest, the backend refuses it (409)
    expect((await admin.post(`devices/${DEVICE}/unlink`)).status()).toBe(204)
    await choosePlace(page)
    await page.getByTestId('test-quest-give').click()
    await expect(page.getByTestId('test-quest-error')).toHaveText('Er is geen communicator gekoppeld.')

    // After reloading the card explains why the test quest is not possible
    await page.reload()
    await expect(page.getByTestId('test-quest-unlinked')).toBeVisible()
    await expect(page.getByTestId('test-quest-give')).toBeDisabled()
    await linkPlayer()
  })

  test('a device that is gone: "Dit apparaat bestaat niet meer."', async ({ page }) => {
    await openCard(page)
    await page.route(`**/api/v1/devices/${DEVICE}/compass`, (route) =>
      route.continue({ url: route.request().url().replace(`/devices/${DEVICE}/`, '/devices/bestaat-niet/') }),
    )
    await chooseMode(page, 'north')
    await expect(page.getByText('Dit apparaat bestaat niet meer.')).toBeVisible()
  })

  test('the API: 422 outside the limits, 403 for the player, 204 when there is nothing to stop', async () => {
    expect((await admin.post('player/test-quest', { data: { place_id: placeId, radius_m: 31 } })).status()).toBe(422)
    expect((await admin.put(`devices/${DEVICE}/compass`, { data: { mode: 'target' } })).status()).toBe(422)
    expect((await player.post('player/test-quest', { data: { place_id: placeId } })).status()).toBe(403)
    expect((await player.delete('player/test-quest')).status()).toBe(403)
    expect((await player.put(`devices/${DEVICE}/compass`, { data: { mode: 'off' } })).status()).toBe(403)
    expect((await admin.delete('player/test-quest')).status()).toBe(204)
  })
})
