import type { Page } from '@playwright/test'

/**
 * Browser-side mocks for e2e: map tiles (PDOK aerial photo, OpenStreetMap) never go online but get a 1x1 png.
 * The backend's own calls (PDOK Locatieserver, Nominatim, Overpass) are answered by `EXTERNAL_FIXTURES_DIR`.
 */
/** APP_PASSWORD of the e2e backend (playwright.config.ts). */
export const E2E_PASSWORD = 'e2e'

const PLACEHOLDER_PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mPMr6+vBwAE/wH+YxQ0WgAAAABJRU5ErkJggg==',
  'base64',
)

const TILE_HOSTS = [/service\.pdok\.nl/, /tile\.openstreetmap\.org/, /tile\.osm\.org/]

export async function mockTiles(page: Page): Promise<void> {
  for (const host of TILE_HOSTS) {
    await page.route(host, (route) => route.fulfill({ status: 200, contentType: 'image/png', body: PLACEHOLDER_PNG }))
  }
}

/** Every other request outside localhost fails, so a test notices when something goes online. */
export async function blockExternal(page: Page): Promise<void> {
  await page.route(/^https?:\/\/(?!localhost)/, (route) => route.abort())
}

export async function login(page: Page, password: string, path = '/speelveld'): Promise<void> {
  await page.goto(path)
  await page.getByTestId('login-password').fill(password)
  await page.getByTestId('login-submit').click()
}
