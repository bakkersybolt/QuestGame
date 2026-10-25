import { expect, test, type Locator, type Page } from '@playwright/test'

import { blockExternal, E2E_PASSWORD, login, mockTiles } from './support/mocks'

/**
 * Flow A of sprint 2 end to end (build plan, "Fase 3 – Integratie", steps 1–7), against the e2e backend with the
 * playfield fixtures (`EXTERNAL_FIXTURES_DIR`: PDOK answers "Meenscharweg 39", Overpass answers `osm_raw.json`).
 *
 * The tests share one database and run in order: the first walks the whole flow on a desktop in the dark theme,
 * the next ones check the same screens at 390 px in the light and the dark theme.
 */
test.describe.configure({ mode: 'serial' })

const OUTSIDE_TEXT = 'Deze plek ligt buiten het speelveld'

async function setTheme(page: Page, theme: 'dark' | 'light'): Promise<void> {
  await page.addInitScript((value) => localStorage.setItem('questgame-theme', value), theme)
}

async function start(page: Page): Promise<void> {
  await blockExternal(page)
  await mockTiles(page)
  await login(page, E2E_PASSWORD)
  await expect(page).toHaveURL(/^http:\/\/localhost:\d+\/speelveld$/)
  await expect(page.locator('.leaflet-container')).toBeVisible()
}

async function openStep(page: Page, step: 'boundary' | 'yard' | 'targets' | 'map'): Promise<void> {
  await page.getByTestId(`play-area-tab-${step}`).click()
  await expect(page.getByTestId(`play-area-step-${step}`)).toHaveAttribute('data-state', 'active')
}

/** The box of the map, measured again: it moves when an alert above it appears or goes away. */
async function mapBox(page: Page) {
  const box = await page.getByTestId('play-area-map').boundingBox()
  if (!box) throw new Error('map not visible')
  return box
}

/** A point of the map, as a fraction of its width and height. */
async function mapPoint(page: Page, fx: number, fy: number): Promise<{ x: number; y: number }> {
  const box = await mapBox(page)
  return { x: box.x + box.width * fx, y: box.y + box.height * fy }
}

async function clickMap(page: Page, fx: number, fy: number): Promise<void> {
  const { x, y } = await mapPoint(page, fx, fy)
  await page.mouse.click(x, y)
}

async function drag(page: Page, from: { x: number; y: number }, to: { x: number; y: number }): Promise<void> {
  await page.mouse.move(from.x, from.y)
  await page.mouse.down()
  await page.mouse.move((from.x + to.x) / 2, (from.y + to.y) / 2, { steps: 5 })
  await page.mouse.move(to.x, to.y, { steps: 5 })
  await page.mouse.up()
}

function center(box: { x: number; y: number; width: number; height: number }) {
  return { x: box.x + box.width / 2, y: box.y + box.height / 2 }
}

/** The numbered marker of target `number` on the Leaflet map. */
function marker(page: Page, number: number): Locator {
  return page.locator('.leaflet-marker-icon').filter({ hasText: new RegExp(`^${number}$`) })
}

/** Step 6b: drag target 1 to the corner of the map, outside the polygon: 422, the toast and back it goes. */
async function dragTargetOutside(page: Page): Promise<void> {
  const target = marker(page, 1)
  const base = page.locator('.play-area-base')
  await expect(target).toBeVisible()
  // Relative to the base marker: the map pans by itself (autoPan) while a marker is dragged to the edge
  const offset = async (): Promise<{ x: number; y: number }> => {
    const [t, b] = [await target.boundingBox(), await base.boundingBox()]
    if (!t || !b) throw new Error('marker not visible')
    return { x: t.x - b.x, y: t.y - b.y }
  }
  const before = await offset()
  const start = await target.boundingBox()
  if (!start) throw new Error('marker not visible')
  const box = await mapBox(page)
  // The map fits the polygon with 24 px padding: the lower left corner lies outside it (and has no controls).
  const patch = page.waitForResponse((r) => r.url().includes('/play-area/places/') && r.request().method() === 'PATCH')
  await drag(page, center(start), { x: box.x + 8, y: box.y + box.height - 8 })
  expect((await patch).status()).toBe(422)
  await expect(page.getByText(OUTSIDE_TEXT)).toBeVisible()
  await expect
    .poll(async () => {
      const after = await offset()
      return Math.hypot(after.x - before.x, after.y - before.y)
    })
    .toBeLessThan(2)
}

/** Waits until the base marker stands still (the `flyTo` to the address is over). */
async function waitForMapToSettle(page: Page): Promise<void> {
  const base = page.locator('.play-area-base')
  await expect(base).toBeVisible()
  const readings: string[] = []
  await expect
    .poll(
      async () => {
        readings.push(JSON.stringify(await base.boundingBox()))
        const recent = readings.slice(-3)
        return recent.length === 3 && new Set(recent).size === 1
      },
      { intervals: [500], timeout: 15_000 },
    )
    .toBe(true)
}

async function expectNoHorizontalScroll(page: Page): Promise<void> {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  expect(overflow).toBeLessThanOrEqual(0)
}

test('flow A: boundaries, yard, targets and the game map (desktop, dark theme)', async ({ page }) => {
  test.setTimeout(90_000)
  await setTheme(page, 'dark')
  await page.setViewportSize({ width: 1280, height: 900 })

  // 1. Log in
  await start(page)
  await expect(page.locator('html')).toHaveClass(/dark/)
  await expect(page.getByTestId('play-area-no-boundary')).toBeVisible()

  // 2. Choose the address "Meenscharweg 39" (PDOK fixture): it becomes the base
  await page.getByTestId('address-search-input').fill('Meenscharweg 39')
  await page.getByTestId('address-result-0').click()
  await expect(page.getByTestId('play-area-address')).toContainText('Meenscharweg 39')
  // The map flies to the address; drawing during the flight misses (tips in the e2e todo)
  await waitForMapToSettle(page)

  // 3. Draw the polygon: four corners around the base and a click on the first corner to close it
  await page.locator('.leaflet-pm-icon-polygon').click()
  const corners: [number, number][] = [
    [0.2, 0.2],
    [0.8, 0.2],
    [0.8, 0.8],
    [0.2, 0.8],
  ]
  for (const [fx, fy] of corners) {
    await clickMap(page, fx, fy)
    await page.waitForTimeout(150)
  }
  // Close the ring with the "Bewaar" action of Geoman: the first vertex can lie under that very button
  await page.locator('.leaflet-pm-action.action-finish').filter({ visible: true }).click()

  // 4. Radius 50 and save
  await page.getByTestId('boundary-radius').fill('50')
  await expect(page.getByTestId('boundary-radius-value')).toHaveText('50 m')
  const saved = page.waitForResponse((r) => r.url().endsWith('/api/v1/play-area') && r.request().method() === 'PUT')
  await page.getByTestId('play-area-save').click()
  expect((await saved).status()).toBe(200)
  await expect(page.getByText('Speelveld opgeslagen.')).toBeVisible()
  await expect(page.getByTestId('play-area-no-boundary')).toHaveCount(0)
  await expect(page.locator('.play-area-circle')).toBeVisible()

  // 5. Yard: two trees and a path from the palette, then drag one tree
  await openStep(page, 'yard')
  await page.getByTestId('yard-palette-tree').click()
  for (const [fx, fy] of [
    [0.4, 0.4],
    [0.6, 0.4],
  ] as const) {
    const created = page.waitForResponse((r) => r.url().endsWith('/yard-features') && r.request().method() === 'POST')
    await clickMap(page, fx, fy)
    expect((await created).status()).toBe(201)
  }
  await page.getByTestId('yard-palette-path').click()
  const pathCreated = page.waitForResponse((r) => r.url().endsWith('/yard-features') && r.request().method() === 'POST')
  await clickMap(page, 0.35, 0.65)
  await page.waitForTimeout(150)
  await clickMap(page, 0.65, 0.65)
  await page.waitForTimeout(150)
  await clickMap(page, 0.65, 0.65) // a click on the last point finishes the line
  expect((await pathCreated).status()).toBe(201)
  await page.getByTestId('yard-palette-path').click() // done placing
  await expect(page.locator('path.yard-feature')).toHaveCount(3)

  await page.locator('.leaflet-pm-icon-drag').click()
  const moved = page.waitForResponse((r) => r.url().includes('/yard-features/') && r.request().method() === 'PATCH')
  await drag(page, await mapPoint(page, 0.4, 0.4), await mapPoint(page, 0.45, 0.5))
  const movedTree = await (await moved).json()
  expect(movedTree.kind).toBe('tree')
  await page.locator('.leaflet-pm-icon-drag').click()

  // 6. Targets: "Voorstel maken", rename number 1 and drag a target outside the polygon
  await openStep(page, 'targets')
  const refresh = page.waitForResponse((r) => r.url().endsWith('/map/refresh'))
  await page.getByTestId('place-refresh').click()
  expect((await refresh).status()).toBe(200)
  const first = page.locator('[data-testid^=place-row-]').filter({ has: page.getByLabel('Doel 1', { exact: true }) })
  await expect(first).toBeVisible()
  await first.getByRole('button', { name: /wijzigen$/ }).click()
  await page.getByTestId('target-name-input').fill('Onze sloot')
  await page.getByTestId('target-edit-submit').click()
  await expect(page.getByTestId('target-edit-dialog')).toBeHidden()
  await expect(first).toContainText('Onze sloot')
  await expect(first).toContainText('aangepast')
  await expect(page.getByText('Plek hernoemd tot ‘Onze sloot’')).toBeVisible()
  await dragTargetOutside(page)

  // 7. The map: the SVG is visible and playfield.json can be downloaded
  await openStep(page, 'map')
  const svg = page.getByTestId('game-map-svg').locator('svg')
  await expect(svg).toBeVisible()
  await expect(svg).toContainText('OpenStreetMap')
  await expect(page.getByTestId('game-map-targets')).toContainText('Onze sloot')
  const download = page.waitForEvent('download')
  await page.getByTestId('playfield-download').click()
  const file = await download
  expect(file.suggestedFilename()).toBe('playfield.json')
  const path = await file.path()
  const { readFile } = await import('node:fs/promises')
  const playfield = JSON.parse(await readFile(path, 'utf-8'))
  expect(playfield.pois.some((poi: { label: string }) => poi.label === 'Onze sloot')).toBe(true)
  expect(playfield.attribution).toContain('OpenStreetMap')
})

for (const theme of ['light', 'dark'] as const) {
  test(`the steps fit on a phone (390 px, ${theme} theme)`, async ({ page }) => {
    await setTheme(page, theme)
    await page.setViewportSize({ width: 390, height: 844 })
    await start(page)
    await expect(page.locator('html')).toHaveClass(theme === 'dark' ? /dark/ : /^(?!.*\bdark\b)/)
    await expectNoHorizontalScroll(page)

    await openStep(page, 'yard')
    await expect(page.getByTestId('yard-palette')).toBeVisible()
    await expectNoHorizontalScroll(page)

    await openStep(page, 'targets')
    await expect(page.locator('[data-testid^=place-row-]').first()).toBeVisible()
    await expectNoHorizontalScroll(page)
    await page.getByTestId('play-area-map').scrollIntoViewIfNeeded()
    await dragTargetOutside(page)

    await openStep(page, 'map')
    await expect(page.getByTestId('game-map-svg').locator('svg')).toBeVisible()
    await expect(page.getByTestId('playfield-download')).toBeVisible()
    await expectNoHorizontalScroll(page)
  })
}
