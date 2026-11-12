import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { mockedApi } from '@/test/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import { outingsEmpty, outingsPage } from '@/test/fixtures/outings'
import { httpError, mountView, settle } from '@/test/helpers'
import type { OutingEvent, OutingList } from '@/types'
import OutingsView from '@/views/outings/OutingsView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  notifyUnauthorized: vi.fn(),
}))
const api = mockedApi()

function answer(...pages: OutingList[]): void {
  for (const page of pages) api.get.mockResolvedValueOnce({ data: page })
  api.get.mockResolvedValue({ data: pages.at(-1) })
}

function emitOuting(event: OutingEvent): void {
  FakeWebSocket.last.emit(event)
}

async function mountOutings(path = '/rondjes') {
  const result = await mountView(OutingsView, path)
  await settle()
  return result
}

describe('OutingsView (#6)', () => {
  beforeEach(() => installFakeWebSocket())
  afterEach(() => {
    vi.resetAllMocks()
    document.body.innerHTML = ''
  })

  it('shows the empty state', async () => {
    answer(outingsEmpty)
    const { wrapper } = await mountOutings()
    expect(api.get).toHaveBeenCalledWith('/outings', { params: { limit: 20, offset: 0 } })
    expect(wrapper.get('[data-testid=outings-empty]').text()).toBe(
      'Nog geen rondjes; ga eerst naar buiten met de controller',
    )
    expect(wrapper.find('[data-testid=outings-paging]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('shows one row per outing with duration, time outside, runs, quest and result', async () => {
    answer(outingsPage)
    const { wrapper } = await mountOutings()
    const rows = wrapper.findAll('[data-testid^=outing-row-]')
    expect(rows.map((r) => r.attributes('data-testid'))).toEqual(['outing-row-3', 'outing-row-2', 'outing-row-1'])
    const done = rows[0]!.findAll('td').map((td) => td.text())
    expect(done.slice(1)).toEqual(['4:00', '4 min', '1', 'Rennen', 'Gehaald'])
    const closed = rows[1]!.findAll('td').map((td) => td.text())
    expect(closed.slice(1)).toEqual(['3:00', '–', '–', 'Geen opdracht', 'Wordt berekend'])
    const partial = rows[2]!.findAll('td').map((td) => td.text())
    expect(partial.slice(1)).toEqual(['11:00', '10 min', '3', 'Rennen', 'Deels (67%)'])
    wrapper.unmount()
  })

  it('opens #7 on a click on a row', async () => {
    answer(outingsPage)
    const { wrapper, router } = await mountOutings()
    await wrapper.get('[data-testid=outing-row-1]').trigger('click')
    await settle()
    expect(router.currentRoute.value.fullPath).toBe('/rondjes/1')
    wrapper.unmount()
  })

  it('filters on ?device= and can clear the filter', async () => {
    answer(outingsPage)
    const { wrapper } = await mountOutings('/rondjes?device=comm-1')
    expect(api.get).toHaveBeenCalledWith('/outings', { params: { limit: 20, offset: 0, device: 'comm-1' } })
    expect(wrapper.get('[data-testid=outings-device-filter]').text()).toContain('Alleen Communicator')
    expect(wrapper.get('[data-testid=outings-clear-filter]').attributes('href')).toBe('/rondjes')
    wrapper.unmount()
  })

  it('pages with "Vorige" and "Volgende" (limit 20)', async () => {
    const many: OutingList = { ...outingsPage, total: 45 }
    answer(many)
    const { wrapper, router } = await mountOutings()
    expect(wrapper.get('[data-testid=outings-range]').text()).toBe('1–3 van 45')
    expect(wrapper.get('[data-testid=outings-previous]').attributes('disabled')).toBeDefined()
    await wrapper.get('[data-testid=outings-next]').trigger('click')
    await settle()
    expect(router.currentRoute.value.query.page).toBe('2')
    expect(api.get).toHaveBeenLastCalledWith('/outings', { params: { limit: 20, offset: 20 } })
    wrapper.unmount()
  })

  it('reloads the first page on a new outing, not on a chunk of a known one', async () => {
    answer(outingsPage)
    const { wrapper } = await mountOutings()
    FakeWebSocket.last.open()
    await settle()
    expect(wrapper.get('[data-testid=outings-view]').attributes('data-socket-status')).toBe('open')
    emitOuting({ type: 'outing', device_id: 'comm-1', outing_id: 3, status: 'evaluated', chunks_received: 5 })
    await settle()
    expect(api.get).toHaveBeenCalledTimes(1)
    emitOuting({ type: 'outing', device_id: 'comm-1', outing_id: 7, status: 'receiving', chunks_received: 1 })
    await settle()
    expect(api.get).toHaveBeenCalledTimes(2)
    emitOuting({ type: 'outing', device_id: 'comm-1', outing_id: 2, status: 'evaluated', chunks_received: 4 })
    await settle()
    expect(api.get).toHaveBeenCalledTimes(3)
    wrapper.unmount()
  })

  it('shows an error with "Opnieuw"', async () => {
    api.get.mockRejectedValueOnce(httpError(500))
    const { wrapper } = await mountOutings()
    expect(wrapper.get('[data-testid=outings-error]').text()).toContain('De rondjes konden niet worden geladen.')
    api.get.mockResolvedValue({ data: outingsPage })
    await wrapper.get('[data-testid=outings-error] button').trigger('click')
    await settle()
    expect(wrapper.findAll('[data-testid^=outing-row-]')).toHaveLength(3)
    wrapper.unmount()
  })
})
