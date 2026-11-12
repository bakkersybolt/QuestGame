import { beforeEach, describe, expect, it, vi } from 'vitest'

import { evaluateOuting, getOuting, listOutings } from '@/services/outings'
import { mockedApi } from '@/test/api'
import { outingEvaluated, outingsPage } from '@/test/fixtures/outings'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

describe('outing services (sprint 6)', () => {
  beforeEach(() => vi.clearAllMocks())

  it('lists a page of outings with the query as params', async () => {
    api.get.mockResolvedValue({ data: outingsPage })
    expect(await listOutings({ limit: 20, offset: 20, device: 'comm-1' })).toEqual(outingsPage)
    expect(api.get).toHaveBeenCalledWith('/outings', { params: { limit: 20, offset: 20, device: 'comm-1' } })
  })

  it('gets one outing', async () => {
    api.get.mockResolvedValue({ data: outingEvaluated })
    expect(await getOuting(4)).toEqual(outingEvaluated)
    expect(api.get).toHaveBeenCalledWith('/outings/4')
  })

  it('evaluates an outing again with POST', async () => {
    api.post.mockResolvedValue({ data: outingEvaluated })
    expect(await evaluateOuting(4)).toEqual(outingEvaluated)
    expect(api.post).toHaveBeenCalledWith('/outings/4/evaluate')
  })

  it('passes errors on to the caller', async () => {
    const error = new Error('409')
    api.post.mockRejectedValue(error)
    await expect(evaluateOuting(5)).rejects.toBe(error)
  })
})
