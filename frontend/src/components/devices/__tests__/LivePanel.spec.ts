import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { toast } from 'vue-sonner'

import LivePanel from '@/components/devices/LivePanel.vue'
import { mockedApi } from '@/test/api'
import { AT, EVENT_AT, makeCommand, makeLiveEvent } from '@/test/fixtures/device'
import { httpError } from '@/test/helpers'
import type { DeviceEvent } from '@/types/device'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
vi.mock('vue-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))
// unovis draws with canvas and SVG measuring, which jsdom lacks; the points are checked via data-points.
vi.mock('@unovis/vue', async () => {
  const { defineComponent, h } = await import('vue')
  const stub = defineComponent({
    inheritAttrs: false,
    setup:
      (_, { slots }) =>
      () =>
        h('div', slots.default?.()),
  })
  return { VisXYContainer: stub, VisLine: stub, VisAxis: stub, VisTooltip: stub, VisCrosshair: stub }
})
const api = mockedApi()

function ack(command_id: string, ok = true, error: string | null = null, name = 'ping'): DeviceEvent {
  return { type: 'ack', device_id: 'firebeetle', at: EVENT_AT, command_id, name, ok, error }
}

function mountPanel(props: Partial<{ online: boolean; active: boolean }> = {}) {
  const wrapper = mount(LivePanel, {
    props: { deviceId: 'firebeetle', online: true, active: true, ...props },
    attachTo: document.body,
  })
  const emit = (event: DeviceEvent) => wrapper.vm.handleEvent(event)
  return { wrapper, emit }
}

describe('LivePanel', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('fills a chart per measurement from live events and shows the real rate', async () => {
    const { wrapper, emit } = mountPanel()
    for (const uptime_ms of [1000, 1200, 1400]) emit(makeLiveEvent({ uptime_ms }))
    emit(makeLiveEvent({ device_id: 'ander', uptime_ms: 1600 }))
    await flushPromises()

    for (const metric of ['heap', 'psram_free', 'rssi', 'chip_temp_c']) {
      expect(wrapper.get(`[data-testid=live-chart-${metric}]`).attributes('data-points')).toBe('3')
    }
    expect(wrapper.get('[data-testid=live-value-heap]').text()).toBe('245,3 KB')
    expect(wrapper.get('[data-testid=live-value-rssi]').text()).toBe('-61 dBm')
    expect(wrapper.get('[data-testid=live-value-chip_temp_c]').text()).toBe('40,5 °C')
    expect(wrapper.get('[data-testid=live-rate]').text()).toBe('5,0 berichten per seconde')
    wrapper.unmount()
  })

  it('keeps only the last 60 s, at most 600 messages, and restarts after a reboot', async () => {
    const { wrapper, emit } = mountPanel()
    // 80 s at 10 Hz: 800 messages, of which only the last 60 s (capped at 600) stay.
    for (let i = 0; i < 800; i++) emit(makeLiveEvent({ uptime_ms: 100_000 + i * 100 }))
    await flushPromises()
    expect(Number(wrapper.get('[data-testid=live-chart-heap]').attributes('data-points'))).toBe(600)

    emit(makeLiveEvent({ uptime_ms: 500 }))
    await flushPromises()
    expect(wrapper.get('[data-testid=live-chart-heap]').attributes('data-points')).toBe('1')
    wrapper.unmount()
  })

  it('does not draw the charts while the tab is hidden, but keeps the data', async () => {
    const { wrapper, emit } = mountPanel({ active: false })
    emit(makeLiveEvent({ uptime_ms: 1000 }))
    await flushPromises()
    expect(wrapper.find('[data-testid=live-chart-heap]').exists()).toBe(false)
    await wrapper.setProps({ active: true })
    expect(wrapper.get('[data-testid=live-chart-heap]').attributes('data-points')).toBe('1')
    wrapper.unmount()
  })

  it('starts with the chosen duration and rate and stops by itself afterwards', async () => {
    api.post.mockResolvedValue({ data: makeCommand({ id: 'l1', name: 'live', args: { seconds: 120, rate_hz: 10 } }) })
    const { wrapper } = mountPanel()
    await wrapper.get('[data-testid=live-seconds-120]').trigger('click')
    await wrapper.get('[data-testid=live-rate-10]').trigger('click')

    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] })
    await wrapper.get('[data-testid=live-start]').trigger('click')
    await flushPromises()
    expect(api.post).toHaveBeenCalledWith('/devices/firebeetle/commands', {
      name: 'live',
      args: { seconds: 120, rate_hz: 10 },
    })
    expect(wrapper.get('[data-testid=live-panel]').attributes('data-live-state')).toBe('running')
    expect(wrapper.get('[data-testid=live-remaining]').text()).toBe('Stopt vanzelf over 120 s')

    vi.advanceTimersByTime(30_000)
    await flushPromises()
    expect(wrapper.get('[data-testid=live-remaining]').text()).toBe('Stopt vanzelf over 90 s')

    vi.advanceTimersByTime(90_000)
    await flushPromises()
    expect(wrapper.get('[data-testid=live-panel]').attributes('data-live-state')).toBe('stopped')
    expect(wrapper.find('[data-testid=live-start]').exists()).toBe(true)
    wrapper.unmount()
  })

  it('stops with seconds 0', async () => {
    api.post.mockResolvedValueOnce({ data: makeCommand({ id: 'l1', name: 'live' }) })
    api.post.mockResolvedValueOnce({ data: makeCommand({ id: 'l2', name: 'live', args: { seconds: 0 } }) })
    const { wrapper } = mountPanel()
    await wrapper.get('[data-testid=live-start]').trigger('click')
    await flushPromises()
    await wrapper.get('[data-testid=live-stop]').trigger('click')
    await flushPromises()
    expect(api.post).toHaveBeenLastCalledWith('/devices/firebeetle/commands', { name: 'live', args: { seconds: 0 } })
    expect(wrapper.get('[data-testid=live-panel]').attributes('data-live-state')).toBe('stopped')
    wrapper.unmount()
  })

  it('shows the latency of the last five pings in ms, newest first', async () => {
    const { wrapper, emit } = mountPanel()
    for (let i = 1; i <= 6; i++) {
      api.post.mockResolvedValueOnce({ data: makeCommand({ id: `p${i}` }) })
      api.get.mockResolvedValueOnce({
        data: [makeCommand({ id: `p${i}`, status: 'acked', acked_at: AT, latency_ms: 10 * i })],
      })
      await wrapper.get('[data-testid=live-ping]').trigger('click')
      await flushPromises()
      expect(wrapper.get('[data-testid=live-ping]').attributes('disabled')).toBeDefined()
      emit(ack(`p${i}`))
      await flushPromises()
    }
    expect(api.get).toHaveBeenLastCalledWith('/devices/firebeetle/commands')
    const shown = wrapper
      .get('[data-testid=live-pings]')
      .findAll('li')
      .map((li) => li.text())
    expect(shown).toEqual(['60 ms', '50 ms', '40 ms', '30 ms', '20 ms'])
    expect(wrapper.get('[data-testid=live-ping]').attributes('disabled')).toBeUndefined()
    wrapper.unmount()
  })

  it('handles a ping ack that arrives before the POST answers', async () => {
    const { wrapper, emit } = mountPanel()
    api.post.mockImplementationOnce(async () => {
      emit(ack('p1'))
      return { data: makeCommand({ id: 'p1' }) }
    })
    api.get.mockResolvedValueOnce({ data: [makeCommand({ id: 'p1', status: 'acked', latency_ms: 12 })] })
    await wrapper.get('[data-testid=live-ping]').trigger('click')
    await flushPromises()
    expect(wrapper.get('[data-testid=live-pings]').text()).toBe('12 ms')
    wrapper.unmount()
  })

  it('disables everything while the controller is offline', async () => {
    const { wrapper } = mountPanel({ online: false })
    expect(wrapper.get('[data-testid=live-offline]').text()).toBe('De controller is niet verbonden')
    expect(wrapper.get('[data-testid=live-start]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[data-testid=live-ping]').attributes('disabled')).toBeDefined()
    await wrapper.setProps({ online: true })
    expect(wrapper.find('[data-testid=live-offline]').exists()).toBe(false)
    expect(wrapper.get('[data-testid=live-start]').attributes('disabled')).toBeUndefined()
    wrapper.unmount()
  })

  it('stops when the controller goes offline', async () => {
    api.post.mockResolvedValue({ data: makeCommand({ id: 'l1', name: 'live' }) })
    const { wrapper, emit } = mountPanel()
    await wrapper.get('[data-testid=live-start]').trigger('click')
    await flushPromises()
    emit({ type: 'status', device_id: 'firebeetle', at: EVENT_AT, state: 'offline' })
    await flushPromises()
    expect(wrapper.get('[data-testid=live-panel]').attributes('data-live-state')).toBe('stopped')
    wrapper.unmount()
  })

  it('shows "Ongeldige instelling" on a 422', async () => {
    api.post.mockRejectedValue(httpError(422, [{ msg: 'too big' }]))
    const { wrapper } = mountPanel()
    await wrapper.get('[data-testid=live-start]').trigger('click')
    await flushPromises()
    expect(toast.error).toHaveBeenCalledWith('Ongeldige instelling')
    expect(wrapper.get('[data-testid=live-panel]').attributes('data-live-state')).toBe('stopped')
    wrapper.unmount()
  })

  it('says the controller is updating when live is refused with busy', async () => {
    api.post.mockResolvedValue({ data: makeCommand({ id: 'l1', name: 'live' }) })
    const { wrapper, emit } = mountPanel()
    await wrapper.get('[data-testid=live-start]').trigger('click')
    await flushPromises()
    emit(ack('l1', false, 'busy', 'live'))
    await flushPromises()
    expect(wrapper.get('[data-testid=live-error]').text()).toBe('De controller is bezig met bijwerken')
    expect(wrapper.get('[data-testid=live-panel]').attributes('data-live-state')).toBe('stopped')
    wrapper.unmount()
  })
})
