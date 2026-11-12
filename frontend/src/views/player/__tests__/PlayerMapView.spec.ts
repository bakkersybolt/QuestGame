import { afterEach, describe, expect, it, vi } from 'vitest'

import { mockedApi } from '@/test/api'
import { playerLoggedIn } from '@/test/fixtures/auth'
import { playerMapNotReady, playerMapReady } from '@/test/fixtures/console'
import { mapSvgSample } from '@/test/fixtures/playArea'
import { httpError, mountView, setAuthState, settle } from '@/test/helpers'
import PlayerMapView from '@/views/player/PlayerMapView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

function answer(playerMap: () => Promise<{ data: unknown }>, svg: () => Promise<{ data: unknown }>): void {
  api.get.mockImplementation((url) => (url === '/player-map' ? playerMap() : svg()))
}

async function mountMap() {
  const result = await mountView(PlayerMapView, '/kaart', () => setAuthState(playerLoggedIn))
  await settle()
  return result
}

describe('PlayerMapView (#11)', () => {
  afterEach(() => vi.resetAllMocks())

  it('shows the map, the base and the places with distance and direction in words', async () => {
    answer(
      () => Promise.resolve({ data: playerMapReady }),
      () => Promise.resolve({ data: mapSvgSample }),
    )
    const { wrapper } = await mountMap()
    expect(api.get).toHaveBeenCalledWith('/player-map')
    expect(api.get).toHaveBeenCalledWith('/play-area/map.svg', { responseType: 'text' })
    expect(wrapper.get('[data-testid=player-map-view]').attributes('data-state')).toBe('ready')
    expect(wrapper.get('[data-testid=player-map-image] img').attributes('src')).toMatch(/^data:image\/svg\+xml/)
    expect(wrapper.get('[data-testid=player-map-base]').text()).toContain('Jouw basis')
    const places = wrapper.get('[data-testid=player-map-places]').text()
    expect(places).toContain('De grote eik')
    expect(places).toContain('26 m noord')
    expect(places).toContain('18 m oost')
    expect(places).toContain('33 m zuid')
    expect(wrapper.text()).toContain('Dit is jouw erf.')
    wrapper.unmount()
  })

  it('shows the last image of Overzij grey at low energy', async () => {
    answer(
      () => Promise.resolve({ data: playerMapReady }),
      () => Promise.resolve({ data: mapSvgSample }),
    )
    const { wrapper } = await mountMap()
    expect(wrapper.get('[data-testid=player-map-overzij-text]').text()).toBe('nog grauw')
    expect(wrapper.find('[data-testid=player-map-overzij-image]').exists()).toBe(false)
    await wrapper.get('[data-testid=player-map-overzij-key]').trigger('click')
    expect(wrapper.get('[data-testid=player-map-overzij-key]').attributes('aria-pressed')).toBe('true')
    expect(wrapper.get('[data-testid=player-map-overzij-image]').attributes('style')).toContain('grayscale(0.95)')
    wrapper.unmount()
  })

  it('shows the distance and direction of the chosen place on the status line', async () => {
    answer(
      () => Promise.resolve({ data: playerMapReady }),
      () => Promise.resolve({ data: mapSvgSample }),
    )
    const { wrapper } = await mountMap()
    await wrapper.get('[data-testid=player-map-places] button').trigger('click')
    expect(wrapper.get('[data-testid=player-map-status]').text()).toContain('De grote eik · 26 m noord')
    wrapper.unmount()
  })

  it('says the map is not ready yet on a 409', async () => {
    answer(
      () => Promise.reject(httpError(playerMapNotReady.status, playerMapNotReady.detail)),
      () => Promise.reject(httpError(409)),
    )
    const { wrapper } = await mountMap()
    expect(wrapper.get('[data-testid=player-map-not-ready]').text()).toBe('De kaart is nog niet klaar.')
    wrapper.unmount()
  })

  it('still shows the places when only the drawing fails', async () => {
    answer(
      () => Promise.resolve({ data: playerMapReady }),
      () => Promise.reject(httpError(500)),
    )
    const { wrapper } = await mountMap()
    expect(wrapper.text()).toContain('De tekening van de kaart laden lukte niet.')
    expect(wrapper.get('[data-testid=player-map-places]').text()).toContain('De grote eik')
    wrapper.unmount()
  })

  it('shows an error with "Opnieuw"', async () => {
    answer(
      () => Promise.reject(httpError(500)),
      () => Promise.resolve({ data: mapSvgSample }),
    )
    const { wrapper } = await mountMap()
    expect(wrapper.get('[data-testid=player-map-error]').text()).toContain('De kaart laden lukte niet.')
    answer(
      () => Promise.resolve({ data: playerMapReady }),
      () => Promise.resolve({ data: mapSvgSample }),
    )
    await wrapper.get('[data-testid=player-map-error] button').trigger('click')
    await settle()
    expect(wrapper.get('[data-testid=player-map-view]').attributes('data-state')).toBe('ready')
    wrapper.unmount()
  })

  it('"Terug" goes to #2', async () => {
    answer(
      () => Promise.resolve({ data: playerMapReady }),
      () => Promise.resolve({ data: mapSvgSample }),
    )
    const { wrapper } = await mountMap()
    expect(wrapper.get('[data-testid=player-map-back]').attributes('href')).toBe('/')
    wrapper.unmount()
  })
})
