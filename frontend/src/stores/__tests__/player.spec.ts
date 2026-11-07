import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import { usePlayerStore } from '@/stores/player'
import { mockedApi } from '@/test/api'
import { playerNew, playerOnboarded } from '@/test/fixtures/console'
import { httpError } from '@/test/helpers'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

describe('player store', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    setActivePinia(createPinia())
  })

  it('loads the player', async () => {
    api.get.mockResolvedValue({ data: playerOnboarded })
    const store = usePlayerStore()
    expect(await store.load()).toEqual(playerOnboarded)
    expect(api.get).toHaveBeenCalledWith('/player')
    expect(store.player).toEqual(playerOnboarded)
  })

  it('saves name and age and keeps the answer', async () => {
    const saved = { ...playerOnboarded, name: 'Noor', age: null }
    api.put.mockResolvedValue({ data: saved })
    const store = usePlayerStore()
    await store.save({ name: 'Noor', age: null })
    expect(api.put).toHaveBeenCalledWith('/player', { name: 'Noor', age: null })
    expect(store.player).toEqual(saved)
  })

  it('resets the onboarding and fetches the player again (the reset answers 204)', async () => {
    api.post.mockResolvedValue({})
    api.get.mockResolvedValue({ data: playerNew })
    const store = usePlayerStore()
    store.player = playerOnboarded
    await store.resetOnboarding()
    expect(api.post).toHaveBeenCalledWith('/player/reset-onboarding')
    expect(store.player).toEqual(playerNew)
  })

  it('rejects with the API error and keeps the player', async () => {
    api.put.mockRejectedValue(httpError(403, 'Dit mag alleen de beheerder'))
    const store = usePlayerStore()
    store.player = playerOnboarded
    await expect(store.save({ name: 'X', age: 9 })).rejects.toMatchObject({ response: { status: 403 } })
    expect(store.player).toEqual(playerOnboarded)
  })
})
