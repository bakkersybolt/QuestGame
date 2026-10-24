import { beforeEach, describe, expect, it, vi } from 'vitest'

import { mockedApi } from '@/test/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import { mountView, settle } from '@/test/helpers'
import DeviceDetailView from '@/views/devices/DeviceDetailView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
vi.mock('vue-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))
const api = mockedApi()

const DEVICE = {
  device_id: 'kas',
  name: 'Kas',
  online: true,
  last_seen_at: '2026-01-01T00:00:00Z',
  firmware: '0.1.0',
  board: 'esp32dev',
  created_at: '2026-01-01T00:00:00Z',
}
const CONTRACT = {
  version: 1,
  commands: { blink: { properties: { times: { type: 'integer', minimum: 1, maximum: 20, default: 3 } } } },
}

function mockGets(telemetry: unknown[] = []) {
  api.get.mockImplementation(async (url: string) => {
    if (url === '/devices/kas') return { data: DEVICE }
    if (url === '/devices/kas/telemetry') return { data: telemetry }
    if (url === '/devices/kas/commands') return { data: [] }
    if (url === '/contract') return { data: CONTRACT }
    throw new Error(`unexpected ${url}`)
  })
}

const now = () => new Date().toISOString()

describe('DeviceDetailView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    installFakeWebSocket()
  })

  it('shows the latest measurement and updates it live', async () => {
    mockGets([{ received_at: now(), uptime_ms: 1, data: { rssi: -61 } }])
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    expect(wrapper.get('[data-testid=measurement-rssi]').text()).toBe('-61')

    FakeWebSocket.last.emit({ type: 'telemetry', device_id: 'kas', at: now(), uptime_ms: 2, data: { rssi: -50 } })
    FakeWebSocket.last.emit({ type: 'telemetry', device_id: 'ander', at: now(), uptime_ms: 2, data: { rssi: -10 } })
    await settle()
    expect(wrapper.get('[data-testid=measurement-rssi]').text()).toBe('-50')
    wrapper.unmount()
  })

  it('sends a command with the contract defaults and shows the ack', async () => {
    mockGets()
    api.post.mockResolvedValue({
      data: {
        id: 'c1',
        name: 'blink',
        args: { times: 3 },
        status: 'sent',
        error: null,
        created_at: now(),
        acked_at: null,
      },
    })
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    await wrapper.get('[data-testid=command-blink]').trigger('click')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/devices/kas/commands', { name: 'blink', args: { times: 3 } })
    expect(wrapper.get('[data-testid=command-status-c1]').text()).toBe('Verstuurd')

    FakeWebSocket.last.emit({
      type: 'ack',
      device_id: 'kas',
      at: now(),
      command_id: 'c1',
      name: 'blink',
      ok: true,
      error: null,
    })
    await settle()
    expect(wrapper.get('[data-testid=command-status-c1]').text()).toBe('Uitgevoerd')
    wrapper.unmount()
  })

  it('shows live logs, newest first', async () => {
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    FakeWebSocket.last.emit({ type: 'log', device_id: 'kas', at: now(), level: 'info', msg: 'eerste' })
    FakeWebSocket.last.emit({ type: 'log', device_id: 'kas', at: now(), level: 'warn', msg: 'tweede' })
    await settle()
    const lines = wrapper.get('[data-testid=logs]').findAll('li')
    expect(lines.map((l) => l.text())).toEqual([
      expect.stringContaining('WARN tweede'),
      expect.stringContaining('INFO eerste'),
    ])
    wrapper.unmount()
  })

  it('goes offline on a status event', async () => {
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    FakeWebSocket.last.emit({ type: 'status', device_id: 'kas', at: now(), state: 'offline' })
    await settle()
    expect(wrapper.get('[data-testid=device-status]').text()).toBe('Offline')
    wrapper.unmount()
  })
})
