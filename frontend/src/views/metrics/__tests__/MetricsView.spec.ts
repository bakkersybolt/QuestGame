import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import GameSettingsPanel from '@/components/metrics/settings/GameSettingsPanel.vue'
import { COLLAPSED_STORAGE_KEY } from '@/composables/useMetricsTimeline'
import { mockedApi } from '@/test/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import {
  liveGameEvent,
  nowAfternoon,
  nowEmpty,
  previewOneChanges,
  timelineAfternoon,
  timelineEmpty,
} from '@/test/fixtures/metrics'
import { httpError, mountView, settle } from '@/test/helpers'
import type { MetricsNow, Timeline } from '@/types'
import MetricsView from '@/views/metrics/MetricsView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  notifyUnauthorized: vi.fn(),
}))
// ECharts measures and draws SVG, which jsdom lacks: a stub that shows which series it got and passes clicks on.
vi.mock('vue-echarts', () => ({
  default: defineComponent({
    name: 'VChart',
    props: { option: { type: Object, required: true } },
    emits: ['click'],
    setup: (props) => () =>
      h('div', {
        'data-series': ((props.option.series ?? []) as Array<{ id: string }>).map((s) => s.id).join(','),
      }),
  }),
}))
const api = mockedApi()

function answer(now: MetricsNow, timeline: Timeline | Error): void {
  api.get.mockImplementation(async (url: string) => {
    if (url === '/metrics/now') return { data: now }
    if (timeline instanceof Error) throw timeline
    return { data: timeline }
  })
}

async function mountMetrics(path = '/metingen') {
  const result = await mountView(MetricsView, path)
  await settle()
  return result
}

describe('MetricsView (#12)', () => {
  beforeEach(() => installFakeWebSocket())
  afterEach(() => {
    vi.resetAllMocks()
    window.localStorage.clear()
    document.body.innerHTML = ''
  })

  it('shows the tiles "Nu" of the afternoon', async () => {
    answer(nowAfternoon, timelineAfternoon)
    const { wrapper } = await mountMetrics()
    expect(wrapper.get('[data-testid=now-device-state]').text()).toBe('Offline')
    expect(wrapper.get('[data-testid=now-energy-value]').text()).toBe('35%')
    expect(wrapper.get('[data-testid=now-energy-detail]').text()).toMatch(/^\+30 om /)
    expect(wrapper.get('[data-testid=now-quest-value]').text()).toBe('Buiten zijn')
    expect(wrapper.get('[data-testid=now-quest-detail]').text()).toBe('Verder opladen, 1 van 3 · +25%')
    expect(wrapper.get('[data-testid=now-battery-detail]').text()).toBe('≈ 9,5 uur loggen over')
    expect(wrapper.get('[data-testid=now-sensors-value]').text()).toBe('1 aandachtspunt')
    expect(wrapper.get('[data-testid=now-sensors-detail]').text()).toBe('Camera: niet gevonden')
    wrapper.unmount()
  })

  it('asks the timeline of today and draws its lanes and the column Hierna', async () => {
    answer(nowAfternoon, timelineAfternoon)
    const { wrapper } = await mountMetrics()
    const call = api.get.mock.calls.find(([url]) => url === '/metrics/timeline')!
    const params = (call[1] as { params: { from: string; to: string } }).params
    expect(new Date(params.to).getTime() - new Date(params.from).getTime()).toBe(24 * 60 * 60 * 1000)
    const series = wrapper.get('[data-series]').attributes('data-series')
    expect(series).toContain('energy')
    expect(series).toContain('outing')
    expect(wrapper.findAll('[data-testid=upcoming-quest]')).toHaveLength(2)
    expect(wrapper.get('[data-testid=metrics-view]').attributes('data-socket-status')).toBe('connecting')
    wrapper.unmount()
  })

  it('shows the empty state', async () => {
    answer(nowEmpty, timelineEmpty)
    const { wrapper } = await mountMetrics()
    expect(wrapper.get('[data-testid=timeline-empty]').text()).toBe(
      'Nog geen metingen. Zet de communicator aan of start de simulator.',
    )
    expect(wrapper.get('[data-testid=now-energy-value]').text()).toBe('–')
    wrapper.unmount()
  })

  it('says when the communicator no longer exists (404)', async () => {
    answer(nowAfternoon, httpError(404))
    const { wrapper } = await mountMetrics()
    expect(wrapper.get('[data-testid=timeline-error]').text()).toContain('Deze communicator bestaat niet meer.')
    wrapper.unmount()
  })

  it('asks another period with the chips', async () => {
    answer(nowAfternoon, timelineAfternoon)
    const { wrapper } = await mountMetrics()
    api.get.mockClear()
    await wrapper.get('[data-testid=period-week]').trigger('click')
    await settle()
    const call = api.get.mock.calls.find(([url]) => url === '/metrics/timeline')!
    const params = (call[1] as { params: { from: string; to: string } }).params
    expect(new Date(params.to).getTime() - new Date(params.from).getTime()).toBeGreaterThan(6 * 24 * 60 * 60 * 1000)
    expect(wrapper.get('[data-testid=period-week]').attributes('aria-pressed')).toBe('true')
    expect(wrapper.get('[data-testid=period-next]').attributes('disabled')).toBeDefined()
    wrapper.unmount()
  })

  it('closes a lane and remembers it in the browser', async () => {
    answer(nowAfternoon, timelineAfternoon)
    const { wrapper } = await mountMetrics()
    await wrapper.get('[data-testid=lane-toggle-steps]').trigger('click')
    expect(wrapper.get('[data-testid=lane-toggle-steps]').attributes('aria-pressed')).toBe('false')
    expect(wrapper.get('[data-series]').attributes('data-series')).not.toContain('steps')
    expect(JSON.parse(window.localStorage.getItem(COLLAPSED_STORAGE_KEY)!)).toEqual({ steps: true })
    wrapper.unmount()
  })

  it('opens #7 on a click on an outing', async () => {
    answer(nowAfternoon, timelineAfternoon)
    const { wrapper, router } = await mountMetrics()
    const chart = wrapper.findComponent({ name: 'VChart' })
    chart.vm.$emit('click', { componentType: 'markArea', name: 'outing-1' })
    await settle()
    expect(router.currentRoute.value.fullPath).toBe('/rondjes/1')
    wrapper.unmount()
  })

  it('adds a live game event and reloads', async () => {
    answer(nowAfternoon, timelineAfternoon)
    const { wrapper } = await mountMetrics()
    FakeWebSocket.last.open()
    api.get.mockClear()
    FakeWebSocket.last.emit(liveGameEvent)
    await new Promise((resolve) => setTimeout(resolve, 1100))
    await settle()
    expect(api.get).toHaveBeenCalledWith('/metrics/now')
    expect(wrapper.get('[data-testid=metrics-view]').attributes('data-socket-status')).toBe('open')
    wrapper.unmount()
  })

  it('shows the tab Instellingen and the trial calculation of the panel in the timeline', async () => {
    answer(nowAfternoon, timelineAfternoon)
    const { wrapper, router } = await mountMetrics('/metingen?tab=instellingen')
    const panel = wrapper.findComponent(GameSettingsPanel)
    expect(panel.exists()).toBe(true)
    panel.vm.$emit('preview', previewOneChanges)
    await router.replace('/metingen')
    await settle()
    expect(wrapper.get('[data-series]').attributes('data-series')).toContain('outdoor_score:preview')
    expect(wrapper.find('[data-testid=timeline-preview-legend]').exists()).toBe(true)
    wrapper.unmount()
  })
})
