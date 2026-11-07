import { beforeEach, describe, expect, it, vi } from 'vitest'

import { setCompass } from '@/services/devices'
import { giveTestQuest, stopTestQuest } from '@/services/player'
import { mockedApi } from '@/test/api'
import { deviceCompassNorth, testQuestCreate, testQuestRead } from '@/test/fixtures/compass'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

describe('compass services (sprint 5b)', () => {
  beforeEach(() => vi.clearAllMocks())

  it('sets the compass stand with PUT and returns the device', async () => {
    api.put.mockResolvedValue({ data: deviceCompassNorth })
    expect(await setCompass('comm-1', 'north')).toEqual(deviceCompassNorth)
    expect(api.put).toHaveBeenCalledWith('/devices/comm-1/compass', { mode: 'north' })
  })

  it('gives a test quest with POST and returns it', async () => {
    api.post.mockResolvedValue({ data: testQuestRead })
    expect(await giveTestQuest(testQuestCreate)).toEqual(testQuestRead)
    expect(api.post).toHaveBeenCalledWith('/player/test-quest', testQuestCreate)
  })

  it('stops the test quest with DELETE', async () => {
    api.delete.mockResolvedValue({})
    await stopTestQuest()
    expect(api.delete).toHaveBeenCalledWith('/player/test-quest')
  })

  it('passes errors on to the caller', async () => {
    const error = new Error('409')
    api.post.mockRejectedValue(error)
    await expect(giveTestQuest(testQuestCreate)).rejects.toBe(error)
  })
})
