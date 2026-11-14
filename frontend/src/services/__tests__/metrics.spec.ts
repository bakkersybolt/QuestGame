import { beforeEach, describe, expect, it, vi } from 'vitest'

import {
  getGameSettings,
  listGameSettingsVersions,
  previewGameSettings,
  restoreGameSettingsVersion,
  saveGameSettings,
} from '@/services/gameSettings'
import { defaultResolution, getMetricsNow, getTimeline } from '@/services/metrics'
import { mockedApi } from '@/test/api'
import {
  nowAfternoon,
  previewOneChanges,
  settingsVersion2,
  settingsVersions,
  timelineAfternoon,
} from '@/test/fixtures/metrics'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

const HOUR = 60 * 60 * 1000

describe('defaultResolution (same table as the backend)', () => {
  const from = new Date('2026-11-01T00:00:00Z')
  it.each([
    [1, 'minute'],
    [24, 'minute'],
    [25, '15m'],
    [24 * 7, '15m'],
    [24 * 8, 'hour'],
    [24 * 31, 'hour'],
    [24 * 32, 'day'],
  ])('%i hours → %s', (hours, resolution) => {
    expect(defaultResolution(from, new Date(from.getTime() + hours * HOUR))).toBe(resolution)
  })
})

describe('metrics services (sprint 6b)', () => {
  beforeEach(() => vi.clearAllMocks())

  it('gets the tiles', async () => {
    api.get.mockResolvedValue({ data: nowAfternoon })
    expect(await getMetricsNow()).toEqual(nowAfternoon)
    expect(api.get).toHaveBeenCalledWith('/metrics/now')
  })

  it('gets the timeline with the query as params', async () => {
    api.get.mockResolvedValue({ data: timelineAfternoon })
    const query = { from: '2026-11-07T14:00:00Z', to: '2026-11-07T15:00:00Z', device: 'comm-1' }
    expect(await getTimeline(query)).toEqual(timelineAfternoon)
    expect(api.get).toHaveBeenCalledWith('/metrics/timeline', { params: query })
  })
})

describe('game settings services (sprint 6b)', () => {
  beforeEach(() => vi.clearAllMocks())

  it('gets the active settings and the versions', async () => {
    api.get.mockResolvedValueOnce({ data: settingsVersion2 }).mockResolvedValueOnce({ data: settingsVersions })
    expect(await getGameSettings()).toEqual(settingsVersion2)
    expect(await listGameSettingsVersions()).toEqual(settingsVersions)
    expect(api.get).toHaveBeenNthCalledWith(1, '/settings/game')
    expect(api.get).toHaveBeenNthCalledWith(2, '/settings/game/versions')
  })

  it('previews, saves and restores', async () => {
    api.post.mockResolvedValueOnce({ data: previewOneChanges })
    const request = { values: { wifi_weak_dbm: -75 }, from: null, to: null }
    expect(await previewGameSettings(request)).toEqual(previewOneChanges)
    expect(api.post).toHaveBeenCalledWith('/settings/game/preview', request)

    const saved = { version: 3, recalculated: 2, skipped_receiving: 1 }
    api.put.mockResolvedValue({ data: saved })
    const update = { values: { wifi_weak_dbm: -75 }, note: 'wifi', recalculate: 'all' as const }
    expect(await saveGameSettings(update)).toEqual(saved)
    expect(api.put).toHaveBeenCalledWith('/settings/game', update)

    api.post.mockResolvedValueOnce({ data: saved })
    expect(await restoreGameSettingsVersion(1)).toEqual(saved)
    expect(api.post).toHaveBeenLastCalledWith('/settings/game/versions/1/restore')
  })
})
