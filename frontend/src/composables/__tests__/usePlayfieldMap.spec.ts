import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { usePlayfieldMap } from '@/composables/usePlayfieldMap'
import { mockedApi } from '@/test/api'
import { mapSvgSample } from '@/test/fixtures/playArea'
import { httpError } from '@/test/helpers'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

describe('usePlayfieldMap', () => {
  beforeEach(() => vi.clearAllMocks())
  afterEach(() => vi.restoreAllMocks())

  it('loads the SVG and reloads it', async () => {
    api.get.mockResolvedValue({ data: mapSvgSample })
    const map = usePlayfieldMap()
    await map.reload()
    expect(api.get).toHaveBeenCalledWith('/play-area/map.svg', { responseType: 'text' })
    expect(map.svg.value).toBe(mapSvgSample)
    expect(map.error.value).toBeNull()
    await map.reload()
    expect(api.get).toHaveBeenCalledTimes(2)
  })

  it('shows the text of the error table on 409', async () => {
    api.get.mockRejectedValue(httpError(409))
    const map = usePlayfieldMap()
    await map.reload()
    expect(map.svg.value).toBeNull()
    expect(map.error.value).toBe('Teken eerst je speelveld')
    expect(map.loading.value).toBe(false)
  })

  it('downloads playfield.json as a file', async () => {
    const playfield = { pois: [], attribution: 'OSM' }
    api.get.mockResolvedValue({ data: playfield })
    const createUrl = vi.fn(() => 'blob:x')
    const revokeUrl = vi.fn()
    vi.stubGlobal('URL', { ...URL, createObjectURL: createUrl, revokeObjectURL: revokeUrl })
    const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})

    const map = usePlayfieldMap()
    await map.downloadPlayfield()

    expect(api.get).toHaveBeenCalledWith('/play-area/playfield.json')
    expect(createUrl).toHaveBeenCalledTimes(1)
    expect(click).toHaveBeenCalledTimes(1)
    const anchor = click.mock.instances[0] as unknown as HTMLAnchorElement
    expect(anchor.download).toBe('playfield.json')
    expect(revokeUrl).toHaveBeenCalledWith('blob:x')
    expect(map.downloading.value).toBe(false)
    vi.unstubAllGlobals()
  })
})
