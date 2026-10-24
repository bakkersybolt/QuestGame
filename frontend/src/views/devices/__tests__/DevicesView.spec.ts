import { beforeEach, describe, expect, it, vi } from 'vitest'

import { mockedApi } from '@/test/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import { httpError, mountView, settle } from '@/test/helpers'
import DevicesView from '@/views/devices/DevicesView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

const DEVICE = {
  device_id: 'kas-links',
  name: 'Kas links',
  online: false,
  last_seen_at: null,
  firmware: '0.1.0',
  board: 'esp32dev',
  created_at: '2026-01-01T00:00:00Z',
}

describe('DevicesView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    installFakeWebSocket()
  })

  it('lists the devices and follows their live status', async () => {
    api.get.mockResolvedValue({ data: [DEVICE] })
    const { wrapper } = await mountView(DevicesView, '/apparaten')
    await settle()
    const row = wrapper.get('[data-testid=device-kas-links]')
    expect(row.text()).toContain('Kas links')
    expect(row.get('[data-testid=device-status]').text()).toBe('Offline')

    FakeWebSocket.last.open()
    FakeWebSocket.last.emit({ type: 'status', device_id: 'kas-links', at: new Date().toISOString(), state: 'online' })
    await settle()
    expect(row.get('[data-testid=device-status]').text()).toBe('Online')
    expect(wrapper.get('[data-testid=live]').text()).toBe('Live bijgewerkt')
    wrapper.unmount()
    expect(FakeWebSocket.last.closed).toBe(true)
  })

  it('shows the empty state with the simulator tip', async () => {
    api.get.mockResolvedValue({ data: [] })
    const { wrapper } = await mountView(DevicesView, '/apparaten')
    await settle()
    expect(wrapper.get('[data-testid=no-devices]').text()).toContain('tools/simulate_device.py')
    wrapper.unmount()
  })

  it('creates a device and shows its credentials once', async () => {
    api.get.mockResolvedValue({ data: [] })
    api.post.mockResolvedValue({
      data: {
        ...DEVICE,
        credentials: { device_id: 'kas-links', mqtt_username: 'kas-links', mqtt_password: 'geheim', mqtt_uri: '' },
      },
    })
    const { wrapper } = await mountView(DevicesView, '/apparaten')
    await settle()
    await wrapper.get('input').setValue('Kas links')
    await wrapper.get('form').trigger('submit')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/devices', { name: 'Kas links' })
    expect(wrapper.get('[data-testid=credentials-password]').text()).toBe('geheim')
    expect(wrapper.get('[data-testid=credentials]').text()).toContain('provision_device.py --device-id kas-links')
    wrapper.unmount()
  })

  it('explains a broker that is down when creating', async () => {
    api.get.mockResolvedValue({ data: [] })
    api.post.mockRejectedValue(httpError(503))
    const { wrapper } = await mountView(DevicesView, '/apparaten')
    await settle()
    await wrapper.get('input').setValue('Kas')
    await wrapper.get('form').trigger('submit')
    await settle()
    expect(wrapper.get('[data-slot=form-alert]').text()).toContain('MQTT-broker is niet bereikbaar')
    wrapper.unmount()
  })

  it('reloads when an unknown device reports itself', async () => {
    api.get.mockResolvedValue({ data: [] })
    const { wrapper } = await mountView(DevicesView, '/apparaten')
    await settle()
    api.get.mockResolvedValue({ data: [DEVICE] })
    FakeWebSocket.last.emit({ type: 'status', device_id: 'kas-links', at: new Date().toISOString(), state: 'online' })
    await settle()
    expect(wrapper.find('[data-testid=device-kas-links]').exists()).toBe(true)
    wrapper.unmount()
  })
})
