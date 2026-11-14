import { describe, expect, it, vi } from 'vitest'

import App from '@/App.vue'
import { mockedApi } from '@/test/api'
import { playerLoggedIn } from '@/test/fixtures/auth'
import { mountView, setAuthState } from '@/test/helpers'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
mockedApi()

describe('MetricsWindowButton', () => {
  it.each(['/', '/kaart'])('opens #12 in a new window for the admin on %s', async (path) => {
    const { wrapper } = await mountView(App, path)
    const link = wrapper.get('[data-testid=metrics-window-open]')
    expect(link.attributes('href')).toBe('/metingen')
    expect(link.attributes('target')).toBe('_blank')
    expect(link.attributes('rel')).toBe('noopener')
    expect(link.text()).toBe('Metingen in nieuw venster')
    wrapper.unmount()
  })

  it('is not shown on an admin screen', async () => {
    const { wrapper } = await mountView(App, '/metingen')
    expect(wrapper.find('[data-testid=metrics-window-open]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('is never shown to a child logged in as player', async () => {
    const { wrapper } = await mountView(App, '/', () => setAuthState(playerLoggedIn))
    expect(wrapper.find('[data-testid=metrics-window-open]').exists()).toBe(false)
    wrapper.unmount()
  })
})
