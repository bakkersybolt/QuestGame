import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import DebugPanel from '@/components/devices/DebugPanel.vue'
import { mockedApi } from '@/test/api'
import { AT, makeComponents, makeRaw } from '@/test/fixtures/device'
import type { RawMessage } from '@/types/device'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
vi.mock('vue-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))
const api = mockedApi()

function serve(journal: RawMessage[], telemetry: unknown[] = []) {
  api.get.mockImplementation(async (url: string) => {
    if (url.endsWith('/messages')) return { data: [...journal].reverse() } // newest first, like the backend
    if (url.endsWith('/telemetry')) return { data: telemetry }
    throw new Error(`onverwachte call ${url}`)
  })
}

async function mountPanel(journal: RawMessage[] = [], telemetry: unknown[] = []) {
  serve(journal, telemetry)
  const wrapper = mount(DebugPanel, {
    props: { deviceId: 'firebeetle', components: makeComponents(), online: true, busy: false },
  })
  await flushPromises()
  return wrapper
}

const rows = (wrapper: Awaited<ReturnType<typeof mountPanel>>) =>
  wrapper
    .findAll('[data-testid^=debug-message-]')
    .filter((row) => row.attributes('data-testid') !== 'debug-message-raw')

describe('DebugPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('shows the journal newest first and filters per part', async () => {
    const gps = makeRaw('telemetry', { uptime_ms: 1, data: { gps_sats: 4 } })
    const mic = makeRaw('log', { level: 'info', msg: 'Microfoon proef CLK 47 DATA 11' })
    const wrapper = await mountPanel([gps, mic])

    expect(rows(wrapper).map((r) => r.attributes('data-testid'))).toEqual([
      `debug-message-${mic.seq}`,
      `debug-message-${gps.seq}`,
    ])
    expect(wrapper.get('[data-testid=debug-count-gps]').text()).toBe('1')

    await wrapper.get('[data-testid=debug-part-microphone]').trigger('click')
    expect(rows(wrapper).map((r) => r.attributes('data-testid'))).toEqual([`debug-message-${mic.seq}`])
    expect(wrapper.get('[data-testid=debug-part-detail]').text()).toBe('SPM1423')
  })

  it('shows a rejected message in red with the reason and its raw text on click', async () => {
    const bad = makeRaw('log', {}, { parsed: null, raw: '{kapot', valid: false, error: 'Invalid JSON' })
    const wrapper = await mountPanel([bad])

    const row = wrapper.get(`[data-testid=debug-message-${bad.seq}]`)
    expect(row.attributes('data-valid')).toBe('false')
    expect(row.text()).toContain('Afgekeurd: Invalid JSON')
    await row.get('button').trigger('click')
    expect(wrapper.get('[data-testid=debug-message-raw]').text()).toContain('{kapot')
  })

  it('adds live raw events, but holds them while paused', async () => {
    const wrapper = await mountPanel()
    expect(wrapper.find('[data-testid=debug-empty]').exists()).toBe(true)

    const first = makeRaw('cmd', { id: 'c1', name: 'test_gps', args: { minutes: 5 } })
    wrapper.vm.handleEvent({ type: 'raw', ...first })
    wrapper.vm.handleEvent({ type: 'raw', ...makeRaw('log', { level: 'info', msg: 'x' }, { device_id: 'ander' }) })
    await flushPromises()
    expect(rows(wrapper)).toHaveLength(1)

    await wrapper.get('[data-testid=debug-pause]').trigger('click')
    wrapper.vm.handleEvent({ type: 'raw', ...makeRaw('ack', { id: 'c1', ok: true }) })
    await flushPromises()
    expect(rows(wrapper)).toHaveLength(1)
    expect(wrapper.get('[data-testid=debug-pause]').text()).toContain('Verder (1)')

    await wrapper.get('[data-testid=debug-pause]').trigger('click')
    expect(rows(wrapper)).toHaveLength(2)
  })

  it('hides live messages by default', async () => {
    const live = makeRaw('live', { uptime_ms: 1, data: { mic_db: -40 } })
    const wrapper = await mountPanel([live])
    expect(rows(wrapper)).toHaveLength(0)

    await wrapper.get('[data-testid=debug-hide-live]').setValue(false)
    expect(rows(wrapper)).toHaveLength(1)
  })

  it('shows the latest value of a part from telemetry and live', async () => {
    const telemetry = [{ received_at: AT, uptime_ms: 1, data: { gps_sats: 2 } }]
    const wrapper = await mountPanel([], telemetry)
    await wrapper.get('[data-testid=debug-part-gps]').trigger('click')
    expect(wrapper.get('[data-testid=debug-value-gps_sats]').text()).toBe('2 satellieten')

    wrapper.vm.handleEvent({ type: 'raw', ...makeRaw('live', { uptime_ms: 2, data: { gps_sats: 5 } }) })
    await flushPromises()
    expect(wrapper.get('[data-testid=debug-value-gps_sats]').text()).toBe('5 satellieten')
  })

  it('sends the test command of the part', async () => {
    const wrapper = await mountPanel()
    await wrapper.get('[data-testid=debug-part-gps]').trigger('click')
    await wrapper.get('[data-testid=debug-test-gps]').trigger('click')
    expect(wrapper.emitted('test')).toEqual([['test_gps']])
  })

  it('shows the diagnosis of the GPS and passes its command on', async () => {
    const diag = makeRaw('diag', { component: 'gps', uptime_ms: 1, data: { sats_used: 2, nmea: [] } })
    const wrapper = await mountPanel([diag])
    expect(wrapper.find('[data-testid=diag-gps]').exists()).toBe(false)

    await wrapper.get('[data-testid=debug-part-gps]').trigger('click')
    expect(wrapper.get('[data-testid=diag-value-sats_used]').text()).toBe('2')
    await wrapper.get('[data-testid=diag-start-gps]').trigger('click')
    expect(wrapper.emitted('command')).toEqual([['diag', { component: 'gps', seconds: 120 }]])

    await wrapper.get('[data-testid=debug-part-imu]').trigger('click')
    expect(wrapper.find('[data-testid^=diag-]').exists()).toBe(false)
  })
})
