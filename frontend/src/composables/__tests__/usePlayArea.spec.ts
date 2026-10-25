import { beforeEach, describe, expect, it, vi } from 'vitest'

import { usePlayArea } from '@/composables/usePlayArea'
import { mockedApi } from '@/test/api'
import {
  fetchOsmAdded,
  fetchOsmNone,
  places,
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
    const result = await state.saveBoundary(squareUtrecht)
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
})
