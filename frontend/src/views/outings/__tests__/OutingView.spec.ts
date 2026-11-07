import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { toast } from 'vue-sonner'

import { mockedApi } from '@/test/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import {
  outingEvaluated,
  outingNoWeather,
  outingNotFound,
  outingPartial,
  outingReceiving,
  outingStillReceiving,
} from '@/test/fixtures/outings'
import { httpError, mountView, settle } from '@/test/helpers'
import type { Outing, OutingEvent } from '@/types'
import OutingView from '@/views/outings/OutingView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  notifyUnauthorized: vi.fn(),
}))
vi.mock('vue-sonner', () => ({ toast: { error: vi.fn(), success: vi.fn() } }))
vi.mock('@unovis/vue', () => import('@/test/unovisStub'))
const api = mockedApi()

function answer(...outings: Outing[]): void {
  for (const outing of outings) api.get.mockResolvedValueOnce({ data: outing })
  api.get.mockResolvedValue({ data: outings.at(-1) })
}

async function mountOuting(outing: Outing) {
  const result = await mountView(OutingView, `/rondjes/${outing.id}`)
  await settle()
  return result
}

function emitOuting(event: OutingEvent): void {
  FakeWebSocket.last.emit(event)
}

describe('OutingView (#7)', () => {
  beforeEach(() => installFakeWebSocket())
  afterEach(() => {
    vi.resetAllMocks()
    document.body.innerHTML = ''
  })

  it('shows an evaluated outing: summary, the result per requirement, timeline and runs', async () => {
    answer(outingEvaluated)
    const { wrapper } = await mountOuting(outingEvaluated)
    expect(api.get).toHaveBeenCalledWith('/outings/4')
    const view = wrapper.get('[data-testid=outing-view]')
    expect(view.attributes('data-state')).toBe('evaluated')
    expect(wrapper.get('[data-testid=outing-duration]').text()).toBe('12:00')
    expect(wrapper.get('[data-testid=outing-outdoor]').text()).toBe('12 min')
    expect(wrapper.get('[data-testid=outing-energy]').text()).toBe('+30%')
    expect(wrapper.get('[data-testid=outing-result]').text()).toBe('Gehaald')
    const runs = wrapper.get('[data-testid=requirement-runs]')
    expect(runs.attributes('data-met')).toBe('true')
    expect(runs.findAll('td').map((td) => td.text())).toEqual(['Renstukken', '3', '3', 'Ja'])
    const timeline = wrapper.get('[data-testid=outing-timeline]')
    expect(timeline.attributes('data-minutes')).toBe('12')
    expect(timeline.attributes('data-outdoor-minutes')).toBe('12')
    expect(wrapper.get('[data-testid=timeline-minute-2]').text()).toContain('21')
    expect(wrapper.get('[data-testid=run-0]').text()).toContain('begin 2:05')
    expect(wrapper.get('[data-testid=run-0]').text()).toContain('22 s')
    expect(wrapper.get('[data-testid=run-0]').text()).toContain('telt mee')
    expect(wrapper.find('[data-testid=outing-no-weather]').exists()).toBe(false)
    expect(wrapper.get('[data-testid=outing-back]').attributes('href')).toBe('/rondjes')
    wrapper.unmount()
  })

  it('shows a partly done outing: 2 of 3, and the run that was too short', async () => {
    answer(outingPartial)
    const { wrapper } = await mountOuting(outingPartial)
    expect(wrapper.get('[data-testid=outing-result]').text()).toBe('Deels (67%)')
    expect(
      wrapper
        .get('[data-testid=requirement-runs]')
        .findAll('td')
        .map((td) => td.text()),
    ).toEqual(['Renstukken', '3', '2', 'Nee'])
    expect(wrapper.get('[data-testid=run-2]').text()).toContain('te kort')
    expect(wrapper.get('[data-testid=outing-timeline]').attributes('data-outdoor-minutes')).toBe('10')
    wrapper.unmount()
  })

  it('says when it was calculated without weather', async () => {
    answer(outingNoWeather)
    const { wrapper } = await mountOuting(outingNoWeather)
    expect(wrapper.get('[data-testid=outing-no-weather]').text()).toContain('Zonder weergegevens berekend')
    wrapper.unmount()
  })

  it('counts the chunks live while receiving, with "Opnieuw berekenen" off, and reloads on a status change', async () => {
    answer(outingReceiving, outingEvaluated)
    const { wrapper } = await mountOuting(outingReceiving)
    const view = wrapper.get('[data-testid=outing-view]')
    expect(view.attributes('data-state')).toBe('receiving')
    expect(view.attributes('data-socket-status')).toBe('connecting')
    FakeWebSocket.last.open()
    await settle()
    expect(view.attributes('data-socket-status')).toBe('open')
    expect(wrapper.get('[data-testid=outing-receiving]').text()).toContain('Stukken komen binnen (12 ontvangen)')
    expect(wrapper.get('[data-testid=outing-evaluate]').attributes('disabled')).toBeDefined()
    expect(wrapper.find('[data-testid=outing-no-timeline]').exists()).toBe(true)

    emitOuting({ type: 'outing', device_id: 'comm-1', outing_id: 99, status: 'receiving', chunks_received: 40 })
    emitOuting({ type: 'outing', device_id: 'comm-1', outing_id: 5, status: 'receiving', chunks_received: 13 })
    await settle()
    expect(wrapper.get('[data-testid=outing-receiving]').text()).toContain('Stukken komen binnen (13 ontvangen)')
    expect(api.get).toHaveBeenCalledTimes(1)

    emitOuting({ type: 'outing', device_id: 'comm-1', outing_id: 5, status: 'evaluated', chunks_received: 14 })
    await settle()
    expect(api.get).toHaveBeenCalledTimes(2)
    expect(view.attributes('data-state')).toBe('evaluated')
    expect(wrapper.find('[data-testid=outing-receiving]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('"Opnieuw berekenen" shows the new result and the toast', async () => {
    answer(outingPartial)
    api.post.mockResolvedValue({ data: outingEvaluated })
    const { wrapper } = await mountOuting(outingPartial)
    await wrapper.get('[data-testid=outing-evaluate]').trigger('click')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/outings/1/evaluate')
    expect(toast.success).toHaveBeenCalledWith('Opnieuw berekend')
    expect(wrapper.get('[data-testid=outing-result]').text()).toBe('Gehaald')
    wrapper.unmount()
  })

  it.each([
    [
      outingStillReceiving.status,
      outingStillReceiving.detail,
      'Dit rondje loopt nog. Wacht tot alle stukken binnen zijn.',
    ],
    [outingNotFound.status, outingNotFound.detail, 'Dit rondje bestaat niet meer.'],
    [500, 'boom', 'Opnieuw berekenen lukte niet. Er ging iets mis op de server. Probeer het later opnieuw.'],
  ])('"Opnieuw berekenen" failing with %i shows the screen text', async (status, detail, text) => {
    answer(outingPartial)
    api.post.mockRejectedValue(httpError(status, detail))
    const { wrapper } = await mountOuting(outingPartial)
    await wrapper.get('[data-testid=outing-evaluate]').trigger('click')
    await settle()
    expect(toast.error).toHaveBeenCalledWith(text)
    wrapper.unmount()
  })

  it('shows "Dit rondje bestaat niet meer." with "Terug naar Rondjes" on a 404', async () => {
    api.get.mockRejectedValue(httpError(outingNotFound.status, outingNotFound.detail))
    const { wrapper } = await mountOuting(outingEvaluated)
    expect(wrapper.get('[data-testid=outing-view]').attributes('data-state')).toBe('not_found')
    const notFound = wrapper.get('[data-testid=outing-not-found]')
    expect(notFound.text()).toContain('Dit rondje bestaat niet meer.')
    expect(notFound.get('a').text()).toBe('Terug naar Rondjes')
    expect(notFound.get('a').attributes('href')).toBe('/rondjes')
    wrapper.unmount()
  })

  it('shows an error with "Opnieuw" when loading fails otherwise', async () => {
    api.get.mockRejectedValueOnce(httpError(500))
    const { wrapper } = await mountOuting(outingEvaluated)
    expect(wrapper.get('[data-testid=outing-error]').text()).toContain('Het rondje kon niet worden geladen.')
    api.get.mockResolvedValue({ data: outingEvaluated })
    await wrapper.get('[data-testid=outing-error] button').trigger('click')
    await settle()
    expect(wrapper.get('[data-testid=outing-view]').attributes('data-state')).toBe('evaluated')
    wrapper.unmount()
  })

  it('says when there was no open quest', async () => {
    const withoutQuest: Outing = {
      ...outingEvaluated,
      quest: null,
      result: { ...outingEvaluated.result!, passed: null, fraction: null, details: [], energy_gained: 0 },
    }
    answer(withoutQuest)
    const { wrapper } = await mountOuting(withoutQuest)
    expect(wrapper.get('[data-testid=outing-no-quest]').text()).toBe('Er stond geen opdracht open tijdens dit rondje.')
    expect(wrapper.get('[data-testid=outing-result]').text()).toBe('Geen opdracht')
    expect(wrapper.find('[data-testid=run-0]').text()).not.toContain('telt mee')
    wrapper.unmount()
  })
})
