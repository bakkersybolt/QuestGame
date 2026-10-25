import { expect, type Locator, type Page } from '@playwright/test'

/**
 * Helpers for the Leaflet + Geoman map in Playwright scenarios. Each one solves a pitfall found in sprint 2
 * (see `play-area.spec.ts`).
 */

export type Point = { x: number; y: number }
export type Box = { x: number; y: number; width: number; height: number }

/** Pitfall: the map moves when an alert above it appears or goes away, so measure its box again every time. */
export async function mapBox(page: Page, testId = 'play-area-map'): Promise<Box> {
  const box = await page.getByTestId(testId).boundingBox()
  if (!box) throw new Error('map not visible')
  return box
}

/** A point of the map in screen pixels, given as a fraction of its width and height (freshly measured). */
export async function mapPoint(page: Page, fx: number, fy: number): Promise<Point> {
  const box = await mapBox(page)
  return { x: box.x + box.width * fx, y: box.y + box.height * fy }
}

/** Pitfall: Leaflet listens to real mouse events; `locator.click()` on the container hits its centre only. */
export async function clickMap(page: Page, fx: number, fy: number): Promise<void> {
  const { x, y } = await mapPoint(page, fx, fy)
  await page.mouse.click(x, y)
}

export function center(box: Box): Point {
  return { x: box.x + box.width / 2, y: box.y + box.height / 2 }
}

/** Pitfall: a single jump from start to end is not seen as a drag by Leaflet; move in steps via a midpoint. */
export async function drag(page: Page, from: Point, to: Point): Promise<void> {
  await page.mouse.move(from.x, from.y)
  await page.mouse.down()
  await page.mouse.move((from.x + to.x) / 2, (from.y + to.y) / 2, { steps: 5 })
  await page.mouse.move(to.x, to.y, { steps: 5 })
  await page.mouse.up()
}

/** Drags the marker behind `locator` by `offset` pixels from its centre. */
export async function dragMarker(page: Page, locator: Locator, offset: Point): Promise<void> {
  const box = await locator.boundingBox()
  if (!box) throw new Error('marker not visible')
  const from = center(box)
  await drag(page, from, { x: from.x + offset.x, y: from.y + offset.y })
}

/**
 * Pitfall: while a marker is dragged to the edge Leaflet pans the map (`autoPan`), so screen positions shift.
 * Measure `marker` relative to a `reference` marker that moves along with the map instead.
 */
export async function relativeOffset(marker: Locator, reference: Locator): Promise<Point> {
  const [m, r] = [await marker.boundingBox(), await reference.boundingBox()]
  if (!m || !r) throw new Error('marker not visible')
  return { x: m.x - r.x, y: m.y - r.y }
}

/**
 * Pitfall: drawing during a `flyTo` misses. Waits until `reference` (default: the base marker) gives three equal
 * readings, 500 ms apart, instead of a fixed pause.
 */
export async function waitForMapToSettle(page: Page, reference: Locator = page.locator('.play-area-base')): Promise<void> {
  await expect(reference).toBeVisible()
  const readings: string[] = []
  await expect
    .poll(
      async () => {
        readings.push(JSON.stringify(await reference.boundingBox()))
        const recent = readings.slice(-3)
        return recent.length === 3 && new Set(recent).size === 1
      },
      { intervals: [500], timeout: 15_000 },
    )
    .toBe(true)
}

/**
 * Draws a Geoman polygon through `points` (fractions of the map). Pitfalls: Geoman needs a short pause between
 * clicks, and the first vertex can lie under the "Bewaar" button, so the ring is closed with that action
 * instead of a click on the first vertex.
 */
export async function drawPolygon(page: Page, points: readonly (readonly [number, number])[]): Promise<void> {
  await page.locator('.leaflet-pm-icon-polygon').click()
  for (const [fx, fy] of points) {
    await clickMap(page, fx, fy)
    await page.waitForTimeout(150)
  }
  await page.locator('.leaflet-pm-action.action-finish').filter({ visible: true }).click()
}
