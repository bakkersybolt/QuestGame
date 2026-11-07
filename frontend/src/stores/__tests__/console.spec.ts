import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useConsoleStore } from '@/stores/console'
import { mockedApi } from '@/test/api'
import { consoleFirstQuest, consoleNotLinked, consoleOnTheWay } from '@/test/fixtures/console'
import { httpError } from '@/test/helpers'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

describe('console store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.resetAllMocks()
  })

  it('loads GET /console', async () => {
    api.get.mockResolvedValue({ data: consoleFirstQuest })
    const store = useConsoleStore()
    await store.load()
    expect(api.get).toHaveBeenCalledWith('/console')
    expect(store.status).toBe('ready')
    expect(store.console).toEqual(consoleFirstQuest)
  })

  it('is not_linked on a 409', async () => {
    api.get.mockRejectedValue(httpError(consoleNotLinked.status, consoleNotLinked.detail))
    const store = useConsoleStore()
    await store.load()
    expect(store.status).toBe('not_linked')
    expect(store.console).toBeNull()
  })

  it('shows an error without data, but keeps the last console when a refresh fails', async () => {
    const store = useConsoleStore()
    api.get.mockRejectedValueOnce(httpError(500))
    await store.load()
    expect(store.status).toBe('error')
    expect(store.error).toBe(
      'Het controlescherm laden lukte niet. Er ging iets mis op de server. Probeer het later opnieuw.',
    )

    api.get.mockResolvedValueOnce({ data: consoleFirstQuest })
    await store.load()
    api.get.mockRejectedValueOnce(httpError(500))
    await store.load()
    expect(store.status).toBe('ready')
    expect(store.console).toEqual(consoleFirstQuest)
  })

  it('fetches once more, not once per signal, when signals arrive during a request', async () => {
    let release!: (value: { data: unknown }) => void
    api.get.mockImplementationOnce(() => new Promise((resolve) => (release = resolve)))
    api.get.mockResolvedValue({ data: consoleOnTheWay })
    const store = useConsoleStore()
    const first = store.load()
    void store.load()
    void store.load()
    release({ data: consoleFirstQuest })
    await first
    expect(api.get).toHaveBeenCalledTimes(2)
    expect(store.console).toEqual(consoleOnTheWay)
  })

  it('marks a message as read', async () => {
    api.get.mockResolvedValue({ data: consoleFirstQuest })
    api.post.mockResolvedValue({})
    const store = useConsoleStore()
    await store.load()
    await store.markRead(1)
    expect(api.post).toHaveBeenCalledWith('/messages/1/read')
    expect(store.console?.messages[0]?.read_at).not.toBeNull()
  })

  it('rejects when marking fails', async () => {
    api.post.mockRejectedValue(httpError(404, 'Bericht niet gevonden'))
    await expect(useConsoleStore().markRead(99)).rejects.toBeTruthy()
  })
})
