import { beforeEach, describe, expect, it, vi } from 'vitest'

import {
  FETCH_OSM_TIMEOUT_MS,
  GEOCODE_TIMEOUT_MS,
  createPlace,
  deletePlace,
  fetchOsmPlaces,
  geocode,
  getPlayArea,
  updatePlace,
  updatePlayArea,
} from '@/services/playArea'
import { mockedApi } from '@/test/api'
import { fetchOsmAdded, geocodeResults, places, playAreaWithPlaces, squareUtrecht } from '@/test/fixtures/playArea'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

describe('playArea service', () => {
  beforeEach(() => vi.clearAllMocks())

  it('gets the play area', async () => {
    api.get.mockResolvedValue({ data: playAreaWithPlaces })
    expect(await getPlayArea()).toEqual(playAreaWithPlaces)
    expect(api.get).toHaveBeenCalledWith('/play-area')
  })

  it('saves name and boundary with PUT', async () => {
    api.put.mockResolvedValue({ data: playAreaWithPlaces })
    await updatePlayArea({ name: 'Speelveld', boundary: squareUtrecht })
    expect(api.put).toHaveBeenCalledWith('/play-area', { name: 'Speelveld', boundary: squareUtrecht })
  })

  it('searches an address with q as a query parameter', async () => {
    api.get.mockResolvedValue({ data: geocodeResults })
    expect(await geocode('Domplein')).toEqual(geocodeResults)
    expect(api.get).toHaveBeenCalledWith('/play-area/geocode', {
      params: { q: 'Domplein' },
      timeout: GEOCODE_TIMEOUT_MS,
    })
  })

  it('fetches OSM places and waits longer than the backend waits for Overpass (60 s)', async () => {
    api.post.mockResolvedValue({ data: fetchOsmAdded })
    expect(await fetchOsmPlaces()).toEqual(fetchOsmAdded)
    expect(api.post).toHaveBeenCalledWith('/play-area/places/fetch-osm', undefined, { timeout: FETCH_OSM_TIMEOUT_MS })
    expect(FETCH_OSM_TIMEOUT_MS).toBeGreaterThan(60_000)
  })

  it('waits longer for an address than the backend waits for Nominatim (10 s)', () => {
    expect(GEOCODE_TIMEOUT_MS).toBeGreaterThan(10_000)
  })

  it('creates, updates and deletes a place', async () => {
    const place = places[1]!
    api.post.mockResolvedValue({ data: place })
    api.patch.mockResolvedValue({ data: place })
    api.delete.mockResolvedValue({})
    await createPlace({ name: place.name, lat: place.lat, lon: place.lon })
    expect(api.post).toHaveBeenCalledWith('/play-area/places', { name: place.name, lat: place.lat, lon: place.lon })
    await updatePlace(4, { enabled: false })
    expect(api.patch).toHaveBeenCalledWith('/play-area/places/4', { enabled: false })
    await deletePlace(4)
    expect(api.delete).toHaveBeenCalledWith('/play-area/places/4')
  })
})
