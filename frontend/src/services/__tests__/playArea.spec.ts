import { beforeEach, describe, expect, it, vi } from 'vitest'

import {
  GEOCODE_TIMEOUT_MS,
  MAP_REFRESH_TIMEOUT_MS,
  createPlace,
  createYardFeature,
  deletePlace,
  deleteYardFeature,
  fetchOsmPlaces,
  geocode,
  getMapSvg,
  getPlayArea,
  getPlayfieldJson,
  listYardFeatures,
  refreshMap,
  updatePlace,
  updatePlayArea,
  updateYardFeature,
} from '@/services/playArea'
import { mockedApi } from '@/test/api'
import {
  fetchOsmAdded,
  geocodeResults,
  mapRefreshResult,
  mapSvgSample,
  places,
  playAreaWithPlaces,
  squareUtrecht,
  yardFeatureCreate,
  yardFeatureCreated,
} from '@/test/fixtures/playArea'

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
    expect(api.post).toHaveBeenCalledWith('/play-area/places/fetch-osm', undefined, { timeout: MAP_REFRESH_TIMEOUT_MS })
  })

  it('makes a proposal and waits longer than the backend waits for Overpass (60 s)', async () => {
    api.post.mockResolvedValue({ data: mapRefreshResult })
    expect(await refreshMap()).toEqual(mapRefreshResult)
    expect(api.post).toHaveBeenCalledWith('/play-area/map/refresh', undefined, { timeout: MAP_REFRESH_TIMEOUT_MS })
    expect(MAP_REFRESH_TIMEOUT_MS).toBeGreaterThan(60_000)
  })

  it('gets the map as SVG text and the playfield.json', async () => {
    api.get.mockResolvedValue({ data: mapSvgSample })
    expect(await getMapSvg()).toContain('<svg')
    expect(api.get).toHaveBeenCalledWith('/play-area/map.svg', { responseType: 'text' })
    api.get.mockResolvedValue({ data: { pois: [] } })
    await getPlayfieldJson()
    expect(api.get).toHaveBeenLastCalledWith('/play-area/playfield.json')
  })

  it('saves the circle and base with PUT, leaving out the rest', async () => {
    api.put.mockResolvedValue({ data: playAreaWithPlaces })
    await updatePlayArea({ radius_m: 60, warning_margin_m: 12, base_lat: 52.98, base_lon: 5.86 })
    expect(api.put).toHaveBeenCalledWith('/play-area', {
      radius_m: 60,
      warning_margin_m: 12,
      base_lat: 52.98,
      base_lon: 5.86,
    })
  })

  it('moves a place and changes its kind with PATCH', async () => {
    api.patch.mockResolvedValue({ data: places[0] })
    await updatePlace(1, { lat: 52.09, lon: 5.121, kind: 'bench' })
    expect(api.patch).toHaveBeenCalledWith('/play-area/places/1', { lat: 52.09, lon: 5.121, kind: 'bench' })
  })

  it('lists, creates, updates and deletes yard features', async () => {
    api.get.mockResolvedValue({ data: [yardFeatureCreated] })
    api.post.mockResolvedValue({ data: yardFeatureCreated })
    api.patch.mockResolvedValue({ data: yardFeatureCreated })
    api.delete.mockResolvedValue({})
    expect(await listYardFeatures()).toEqual([yardFeatureCreated])
    expect(api.get).toHaveBeenCalledWith('/play-area/yard-features')
    expect(await createYardFeature(yardFeatureCreate)).toEqual(yardFeatureCreated)
    expect(api.post).toHaveBeenCalledWith('/play-area/yard-features', yardFeatureCreate)
    await updateYardFeature(41, { label: null, crown_radius_m: 3 })
    expect(api.patch).toHaveBeenCalledWith('/play-area/yard-features/41', { label: null, crown_radius_m: 3 })
    await deleteYardFeature(41)
    expect(api.delete).toHaveBeenCalledWith('/play-area/yard-features/41')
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
