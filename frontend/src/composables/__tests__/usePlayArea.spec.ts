import { beforeEach, describe, expect, it, vi } from 'vitest'

import { boundaryUpdate, usePlayArea } from '@/composables/usePlayArea'
import { mockedApi } from '@/test/api'
import {
  fetchOsmAdded,
  fetchOsmNone,
  mapRefreshResult,
  meenscharwegTargets,
  places,
  playAreaBoundaryCircle,
  playAreaWithTargets,
  yardFeatureCreate,
  yardFeatureCreated,
  playAreaBoundaryNoPlaces,
  playAreaEmpty,
  playAreaWithPlaces,
  squareUtrecht,
} from '@/test/fixtures/playArea'
import { httpError } from '@/test/helpers'
import type { Place } from '@/types'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

async function loaded(playArea = playAreaWithPlaces) {
  api.get.mockResolvedValueOnce({ data: playArea })
  const state = usePlayArea()
  await state.load()
  return state
}

describe('usePlayArea', () => {
  beforeEach(() => vi.clearAllMocks())

  it('loads the play area in the order of the backend', async () => {
    const state = await loaded()
    expect(state.loading.value).toBe(false)
    expect(state.loadError.value).toBeNull()
    expect(state.hasBoundary.value).toBe(true)
    expect(state.places.value.map((p) => p.id)).toEqual([1, 4, 2, 5, 3])
  })

  it('knows a play area without a boundary', async () => {
    const state = await loaded(playAreaEmpty)
    expect(state.hasBoundary.value).toBe(false)
    expect(state.places.value).toEqual([])
  })

  it('keeps a Dutch load error and can load again', async () => {
    api.get.mockRejectedValueOnce(httpError(500))
    const state = usePlayArea()
    await state.load()
    expect(state.loadError.value).toContain('Het speelveld kon niet worden geladen.')
    expect(state.playArea.value).toBeNull()

    api.get.mockResolvedValueOnce({ data: playAreaEmpty })
    await state.load()
    expect(state.loadError.value).toBeNull()
    expect(state.playArea.value).toEqual(playAreaEmpty)
  })

  it('saves the boundary with the name and counts the places that went off', async () => {
    const state = await loaded()
    const saved = {
      ...playAreaWithPlaces,
      places: places.map((p): Place => (p.id === 5 ? { ...p, enabled: false } : p)),
    }
    api.put.mockResolvedValueOnce({ data: saved })
    const result = await state.saveBoundary({ boundary: squareUtrecht })
    expect(api.put).toHaveBeenCalledWith('/play-area', { name: 'Speelveld', boundary: squareUtrecht })
    expect(result.switchedOff).toBe(1)
    expect(state.playArea.value).toEqual(saved)
    expect(state.saving.value).toBe(false)
  })

  it('takes the full list from fetch-osm', async () => {
    const state = await loaded(playAreaBoundaryNoPlaces)
    api.post.mockResolvedValueOnce({ data: fetchOsmAdded })
    const result = await state.fetchOsm()
    expect(result.added).toBe(3)
    expect(state.places.value).toEqual(fetchOsmAdded.places)
    expect(state.nothingFound.value).toBe(false)
    expect(state.fetching.value).toBe(false)
  })

  it('marks "nothing found" when OSM gives nothing and there are no places', async () => {
    const state = await loaded(playAreaBoundaryNoPlaces)
    api.post.mockResolvedValueOnce({ data: fetchOsmNone })
    await state.fetchOsm()
    expect(state.nothingFound.value).toBe(true)

    api.post.mockResolvedValueOnce({ data: places[1] })
    await state.addPlace('de grote eik', 52.0905, 5.121)
    expect(state.nothingFound.value).toBe(false)
  })

  it('does not mark "nothing found" when a fetch adds nothing to existing places', async () => {
    const state = await loaded()
    api.post.mockResolvedValueOnce({ data: { added: 0, places } })
    await state.fetchOsm()
    expect(state.nothingFound.value).toBe(false)
  })

  it('adds an own place at the end', async () => {
    const state = await loaded()
    const created: Place = {
      id: 9,
      name: 'Hek',
      kind: 'custom',
      lat: 52.09,
      lon: 5.121,
      source: 'custom',
      osm_id: null,
      enabled: true,
      user_edited: false,
      number: null,
      distance_m: 20,
      direction: 'N',
      bearing_deg: 0,
    }
    api.post.mockResolvedValueOnce({ data: created })
    await state.addPlace('Hek', 52.09, 5.121)
    expect(api.post).toHaveBeenCalledWith('/play-area/places', { name: 'Hek', lat: 52.09, lon: 5.121 })
    expect(state.places.value.at(-1)).toEqual(created)
  })

  it('replaces an updated place where it is', async () => {
    const state = await loaded()
    api.patch.mockResolvedValueOnce({ data: { ...places[2], enabled: false } })
    await state.updatePlace(2, { enabled: false })
    expect(state.places.value.map((p) => p.id)).toEqual([1, 4, 2, 5, 3])
    expect(state.places.value[2]?.enabled).toBe(false)
  })

  it('removes a deleted place', async () => {
    const state = await loaded()
    api.delete.mockResolvedValueOnce({})
    await state.removePlace(4)
    expect(state.places.value.map((p) => p.id)).toEqual([1, 2, 5, 3])
  })

  it('throws an API error and leaves the state as it was', async () => {
    const state = await loaded()
    api.delete.mockRejectedValueOnce(httpError(404))
    await expect(state.removePlace(2)).rejects.toThrow()
    expect(state.places.value).toHaveLength(5)

    api.post.mockRejectedValueOnce(httpError(502))
    await expect(state.fetchOsm()).rejects.toThrow()
    expect(state.fetching.value).toBe(false)
  })

  describe('sprint 2', () => {
    it('sends only the changed fields of stap 1, with the name', () => {
      expect(boundaryUpdate('Speelveld', {})).toEqual({ name: 'Speelveld' })
      expect(
        boundaryUpdate('Speelveld', {
          boundary: squareUtrecht,
          address: 'Meenscharweg 39',
          base: { lat: 52.98, lon: 5.86 },
          radiusM: 60,
          warningMarginM: 12,
        }),
      ).toEqual({
        name: 'Speelveld',
        boundary: squareUtrecht,
        address: 'Meenscharweg 39',
        base_lat: 52.98,
        base_lon: 5.86,
        radius_m: 60,
        warning_margin_m: 12,
      })
      expect(boundaryUpdate('Speelveld', { base: null })).toEqual({ name: 'Speelveld', base_lat: null, base_lon: null })
    })

    it('moves a target and keeps the answer where it is', async () => {
      const state = await loaded(playAreaWithTargets)
      const target = meenscharwegTargets[1]!
      api.patch.mockResolvedValueOnce({ data: { ...target, lat: 52.985, lon: 5.8636 } })
      await state.movePlace(target.id, { lat: 52.985, lon: 5.8636 })
      expect(api.patch).toHaveBeenCalledWith(`/play-area/places/${target.id}`, { lat: 52.985, lon: 5.8636 })
      expect(state.places.value[1]?.lat).toBe(52.985)
    })

    it('puts a refused target back as a new object with the saved position', async () => {
      const state = await loaded(playAreaWithTargets)
      const target = meenscharwegTargets[1]!
      api.patch.mockRejectedValueOnce(httpError(422))
      await expect(state.movePlace(target.id, { lat: 53, lon: 6 })).rejects.toThrow()
      expect(state.places.value[1]).toEqual(target)
      expect(state.places.value[1]).not.toBe(target)
    })

    it('adds, updates and removes yard features', async () => {
      const state = await loaded(playAreaBoundaryCircle)
      api.post.mockResolvedValueOnce({ data: yardFeatureCreated })
      await state.addYardFeature(yardFeatureCreate)
      expect(api.post).toHaveBeenCalledWith('/play-area/yard-features', yardFeatureCreate)
      expect(state.yardFeatures.value).toEqual([yardFeatureCreated])

      api.patch.mockResolvedValueOnce({ data: { ...yardFeatureCreated, crown_radius_m: 4 } })
      await state.updateYardFeature(41, { crown_radius_m: 4 })
      expect(state.yardFeatures.value[0]?.crown_radius_m).toBe(4)

      api.patch.mockRejectedValueOnce(httpError(422))
      const before = state.yardFeatures.value[0]
      await expect(state.updateYardFeature(41, { crown_radius_m: 40 })).rejects.toThrow()
      expect(state.yardFeatures.value[0]).toEqual(before)
      expect(state.yardFeatures.value[0]).not.toBe(before)

      api.delete.mockResolvedValueOnce({})
      await state.removeYardFeature(41)
      expect(api.delete).toHaveBeenCalledWith('/play-area/yard-features/41')
      expect(state.yardFeatures.value).toEqual([])
    })

    it('loads the play area again after "Voorstel maken"', async () => {
      const state = await loaded(playAreaBoundaryCircle)
      api.post.mockResolvedValueOnce({ data: mapRefreshResult })
      api.get.mockResolvedValueOnce({ data: playAreaWithTargets })
      const result = await state.refreshMap()
      expect(api.post).toHaveBeenCalledWith('/play-area/map/refresh', undefined, expect.anything())
      expect(result).toEqual(mapRefreshResult)
      expect(state.places.value).toEqual(meenscharwegTargets)
      expect(state.fetching.value).toBe(false)
    })
  })
})
