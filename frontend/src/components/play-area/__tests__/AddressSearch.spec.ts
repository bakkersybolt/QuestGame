import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import AddressSearch from '@/components/play-area/AddressSearch.vue'
import { mockedApi } from '@/test/api'
import { geocodeEmpty, geocodeResults } from '@/test/fixtures/playArea'
import { httpError } from '@/test/helpers'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

async function type(wrapper: ReturnType<typeof mount>, value: string): Promise<void> {
  await wrapper.get('[data-testid=address-search-input]').setValue(value)
  vi.advanceTimersByTime(400)
  await flushPromises()
}

describe('AddressSearch', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.useFakeTimers()
  })
  afterEach(() => vi.useRealTimers())

  it('searches after a pause, from 3 characters, and emits the choice', async () => {
    api.get.mockResolvedValue({ data: geocodeResults })
    const wrapper = mount(AddressSearch)
    await type(wrapper, 'Do')
    expect(api.get).not.toHaveBeenCalled()

    await wrapper.get('[data-testid=address-search-input]').setValue('Dom')
    await wrapper.get('[data-testid=address-search-input]').setValue('Dompl')
    vi.advanceTimersByTime(400)
    await flushPromises()
    expect(api.get).toHaveBeenCalledTimes(1)
    expect(api.get).toHaveBeenCalledWith('/play-area/geocode', expect.objectContaining({ params: { q: 'Dompl' } }))
    expect(wrapper.findAll('[data-testid^=address-result-]')).toHaveLength(3)

    await wrapper.get('[data-testid=address-result-1]').trigger('click')
    expect(wrapper.emitted('select')).toEqual([[geocodeResults[1]]])
    expect(wrapper.find('[data-testid=address-results]').exists()).toBe(false)
  })

  it('shows every result, also two with the same name and spot (Nominatim sends such doubles)', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
    api.get.mockResolvedValueOnce({ data: geocodeResults })
    api.get.mockResolvedValueOnce({ data: [geocodeResults[1], geocodeResults[1]] })
    const wrapper = mount(AddressSearch)
    await type(wrapper, 'Domplein')
    // Vue only checks keys when it updates a list, so search twice
    await type(wrapper, 'Domplein Utrecht')
    expect(wrapper.findAll('[data-testid^=address-result-]')).toHaveLength(2)
    expect(warn.mock.calls.flat().join(' ')).not.toContain('Duplicate keys')
    warn.mockRestore()
  })

  it('says when no address was found', async () => {
    api.get.mockResolvedValue({ data: geocodeEmpty })
    const wrapper = mount(AddressSearch)
    await type(wrapper, 'Nergensland')
    expect(wrapper.get('[data-testid=address-empty]').text()).toContain('Geen adres gevonden')
  })

  it('shows the text of the error table when the search fails', async () => {
    api.get.mockRejectedValue(httpError(502, 'Nominatim down'))
    const wrapper = mount(AddressSearch)
    await type(wrapper, 'Domplein')
    expect(wrapper.get('[data-testid=address-error]').text()).toBe(
      'Het adres kon niet worden gezocht, probeer het later opnieuw',
    )
  })

  it('ignores an older answer that arrives after a newer search', async () => {
    let resolveFirst: (value: { data: unknown }) => void = () => {}
    api.get
      .mockReturnValueOnce(new Promise((resolve) => (resolveFirst = resolve)))
      .mockResolvedValueOnce({ data: geocodeEmpty })
    const wrapper = mount(AddressSearch)
    await type(wrapper, 'Domplein')
    await type(wrapper, 'Nergensland')
    resolveFirst({ data: geocodeResults })
    await flushPromises()
    expect(wrapper.find('[data-testid=address-results]').exists()).toBe(false)
    expect(wrapper.find('[data-testid=address-empty]').exists()).toBe(true)
  })
})
