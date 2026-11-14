import { beforeEach, describe, expect, it, vi } from 'vitest'

import { formatSettingValue, rangeMessage, useGameSettings, VERSION_GONE } from '@/composables/useGameSettings'
import { mockedApi } from '@/test/api'
import { httpError } from '@/test/helpers'
import { previewOneChanges, settingsVersion0, settingsVersion2, settingsVersions } from '@/test/fixtures/metrics'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const toastError = vi.fn()
vi.mock('vue-sonner', () => ({ toast: { error: (m: string) => toastError(m), success: vi.fn() } }))

const api = mockedApi()

function mockLoad(settings = settingsVersion0, versions = settingsVersions) {
  api.get.mockImplementation(async (url: string) => ({
    data: url === '/settings/game' ? settings : versions,
  }))
}

describe('useGameSettings', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('loads settings in the design order of groups', async () => {
    mockLoad()
    const s = useGameSettings()
    await s.load()
    expect(s.groups.value.map((g) => g.label)).toEqual(['Buiten-score', 'Rondjes', 'Renstukken', 'Energie'])
    expect(s.versions.value).toHaveLength(2)
    expect(s.settingByKey.value.get('wifi_weak_dbm')?.unit).toBe('dBm')
  })

  it('shows a toast when loading fails', async () => {
    api.get.mockRejectedValue(httpError(500))
    const s = useGameSettings()
    await s.load()
    expect(toastError).toHaveBeenCalledWith(expect.stringContaining('konden niet worden geladen'))
  })

  it('keeps the preview and rethrows its errors', async () => {
    api.post.mockResolvedValueOnce({ data: previewOneChanges })
    const s = useGameSettings()
    await s.runPreview({ values: {} })
    expect(s.preview.value).toEqual(previewOneChanges)
    api.post.mockRejectedValueOnce(httpError(422, []))
    await expect(s.runPreview({ values: {} })).rejects.toBeTruthy()
    expect(s.previewing.value).toBe(false)
  })

  it('saves, clears the preview and reloads', async () => {
    mockLoad(settingsVersion2)
    api.put.mockResolvedValue({ data: { version: 3, recalculated: 2, skipped_receiving: 1 } })
    const s = useGameSettings()
    s.preview.value = previewOneChanges
    const saved = await s.save({ values: { wifi_weak_dbm: -75 }, note: null, recalculate: 'all' })
    expect(saved.version).toBe(3)
    expect(api.put).toHaveBeenCalledWith('/settings/game', {
      values: { wifi_weak_dbm: -75 },
      note: null,
      recalculate: 'all',
    })
    expect(s.preview.value).toBeNull()
    expect(s.current.value?.version).toBe(2)
  })

  it('restore 404 shows the version text', async () => {
    api.post.mockRejectedValue(httpError(404))
    const s = useGameSettings()
    expect(await s.restore(9)).toBeNull()
    expect(toastError).toHaveBeenCalledWith(VERSION_GONE)
    expect(s.restoring.value).toBeNull()
  })

  it('formats values and ranges', () => {
    expect(formatSettingValue(0.35, '')).toBe('0,35')
    expect(formatSettingValue(15, '%')).toBe('15%')
    expect(rangeMessage({ min: -100, max: -30, unit: 'dBm' })).toBe('Kies een waarde van -100 tot -30 dBm.')
  })
})
