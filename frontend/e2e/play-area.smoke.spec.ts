import { expect, test } from '@playwright/test'

import { blockExternal, E2E_PASSWORD, login, mockTiles } from './support/mocks'

test('logs in and opens the play area with the map', async ({ page }) => {
  await blockExternal(page)
  await mockTiles(page)
  await login(page, E2E_PASSWORD)
  // Stricter than /\/speelveld/: that also matches /inloggen?redirect=/speelveld
  await expect(page).toHaveURL(/^http:\/\/localhost:\d+\/speelveld$/)
  await expect(page.getByTestId('play-area-no-boundary')).toBeVisible()
  await expect(page.getByTestId('play-area-map')).toBeVisible()
  await expect(page.locator('.leaflet-container')).toBeVisible()
})
