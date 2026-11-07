import { SelectRoot } from 'reka-ui'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { mockedApi } from '@/test/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import { makeComponents, makeDevice, makeInfoEvent, makeLiveEvent } from '@/test/fixtures/device'
import {
  compassNorth,
  makeTargetTelemetryEvent,
  telemetryHeadingOnly,
  telemetryWithTarget,
} from '@/test/fixtures/compass'
import { playAreaWithPlaces } from '@/test/fixtures/playArea'
import { mountView, settle } from '@/test/helpers'
import type { Device } from '@/types/device'
import DeviceDetailView from '@/views/devices/DeviceDetailView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
vi.mock('vue-sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }))
// unovis draws with canvas and SVG measuring, which jsdom lacks (shared stub in src/test/unovisStub.ts)
vi.mock('@unovis/vue', () => import('@/test/unovisStub'))
const api = mockedApi()

let DEVICE: Device = makeDevice({ device_id: 'kas', name: 'Kas' })
const CONTRACT_COMMANDS: Record<string, { properties: Record<string, unknown> }> = {
  blink: { properties: { times: { type: 'integer', minimum: 1, maximum: 20, default: 3 } } },
}
const CONTRACT = { version: 1, commands: CONTRACT_COMMANDS }

function mockGets(telemetry: unknown[] = []) {
  api.get.mockImplementation(async (url: string) => {
    if (url === '/devices/kas') return { data: DEVICE }
    if (url === '/devices/kas/telemetry') return { data: telemetry }
    if (url === '/devices/kas/commands') return { data: [] }
    if (url === '/contract') return { data: CONTRACT }
    if (url === '/play-area') return { data: playAreaWithPlaces }
    throw new Error(`unexpected ${url}`)
  })
}

const now = () => new Date().toISOString()

describe('DeviceDetailView', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    installFakeWebSocket()
    DEVICE = makeDevice({ device_id: 'kas', name: 'Kas' })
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

  it('shows the parts, updates them on a components event and fills them with live data', async () => {
    mockGets([{ received_at: now(), uptime_ms: 1, data: { temp_c: 20.5 } }])
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    expect(wrapper.find('[data-testid=components-empty]').exists()).toBe(true)

    FakeWebSocket.last.emit({ type: 'components', device_id: 'kas', at: now(), components: makeComponents() })
    FakeWebSocket.last.emit(makeLiveEvent({ device_id: 'kas', data: { button_pressed: 1 } }))
    await settle()
    expect(wrapper.get('[data-testid=component-state-camera]').text()).toBe('Niet gevonden')
    expect(wrapper.get('[data-testid=component-values-climate]').text()).toBe('20,5 °C')
    expect(wrapper.get('[data-testid=component-values-button]').text()).toBe('ingedrukt')
    wrapper.unmount()
  })

  it('sends test_speaker from the parts with the contract default', async () => {
    DEVICE = makeDevice({ device_id: 'kas', name: 'Kas', components: makeComponents() })
    CONTRACT_COMMANDS.test_speaker = {
      properties: { seconds: { type: 'integer', minimum: 1, maximum: 3, default: 1 } },
    }
    mockGets()
    api.post.mockResolvedValue({
      data: { id: 's1', name: 'test_speaker', args: { seconds: 1 }, status: 'sent', error: null, created_at: now() },
    })
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    await wrapper.get('[data-testid=component-test-speaker]').trigger('click')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/devices/kas/commands', { name: 'test_speaker', args: { seconds: 1 } })
    delete CONTRACT_COMMANDS.test_speaker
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

  it('links to the outings of this device', async () => {
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    const link = wrapper.get('[data-testid=device-outings-link]')
    expect(link.text()).toBe('Rondjes van dit apparaat')
    expect(link.attributes('href')).toBe('/rondjes?device=kas')
    wrapper.unmount()
  })

  it('shows IP and the reason of the last start on Overzicht', async () => {
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    expect(wrapper.get('[data-testid=tab-content-overview]').attributes('hidden')).toBeUndefined()
    expect(wrapper.get('[data-testid=info-ip]').text()).toBe('192.168.1.42')
    expect(wrapper.get('[data-testid=info-reset-reason]').text()).toBe('Normaal aangezet')
    expect(wrapper.find('[data-testid=rollback-warning]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('warns after a rollback', async () => {
    DEVICE = makeDevice({ device_id: 'kas', reset_reason: 'ota_rollback' })
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    expect(wrapper.get('[data-testid=info-reset-reason]').text()).toBe('Teruggezet na mislukte update')
    expect(wrapper.get('[data-testid=rollback-warning]').text()).toContain(
      'De laatste update startte niet goed op; de vorige versie draait weer',
    )
    wrapper.unmount()
  })

  it('shows an unknown reset reason as "Onbekend" and a missing IP as not known yet', async () => {
    // Cast: the backend passes the string on as is, so a reason outside the contract list can arrive.
    DEVICE = makeDevice({ device_id: 'kas', ip: null, reset_reason: 'cosmic_ray' as Device['reset_reason'] })
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    expect(wrapper.get('[data-testid=info-reset-reason]').text()).toBe('Onbekend')
    expect(wrapper.get('[data-testid=info-ip]').text()).toBe('Nog niet bekend')
    wrapper.unmount()
  })

  it('updates firmware, IP and reset reason live on an info event', async () => {
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    FakeWebSocket.last.emit(
      makeInfoEvent({ device_id: 'kas', firmware: '0.2.0', ip: '192.168.1.77', reset_reason: 'ota_rollback' }),
    )
    await settle()
    expect(wrapper.get('[data-testid=info-firmware]').text()).toBe('0.2.0')
    expect(wrapper.get('[data-testid=info-ip]').text()).toBe('192.168.1.77')
    expect(wrapper.find('[data-testid=rollback-warning]').exists()).toBe(true)

    // Older firmware sends no ip/reset_reason: keep what is known.
    const older = makeInfoEvent({ device_id: 'kas' })
    delete older.ip
    delete older.reset_reason
    FakeWebSocket.last.emit(older)
    await settle()
    expect(wrapper.get('[data-testid=info-ip]').text()).toBe('192.168.1.77')
    wrapper.unmount()
  })

  it('opens the Live tab from the query and follows back and forward', async () => {
    mockGets()
    const { wrapper, router } = await mountView(DeviceDetailView, '/apparaten/kas?tab=live')
    await settle()
    expect(wrapper.get('[data-testid=tab-content-live]').attributes('hidden')).toBeUndefined()
    expect(wrapper.get('[data-testid=tab-content-overview]').attributes('hidden')).toBeDefined()

    await wrapper.get('[data-testid=tab-overview]').trigger('mousedown', { button: 0 })
    await settle()
    expect(router.currentRoute.value.query.tab).toBeUndefined()
    expect(wrapper.get('[data-testid=tab-content-overview]').attributes('hidden')).toBeUndefined()

    router.back()
    await settle()
    expect(router.currentRoute.value.query.tab).toBe('live')
    expect(wrapper.get('[data-testid=tab-content-live]').attributes('hidden')).toBeUndefined()

    router.forward()
    await settle()
    expect(router.currentRoute.value.query.tab).toBeUndefined()
    expect(wrapper.get('[data-testid=tab-content-overview]').attributes('hidden')).toBeUndefined()

    await wrapper.get('[data-testid=tab-live]').trigger('mousedown', { button: 0 })
    await settle()
    expect(router.currentRoute.value.query.tab).toBe('live')
    wrapper.unmount()
  })

  it('passes live events to the Live tab, also while Overzicht is open', async () => {
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    FakeWebSocket.last.open()
    await settle()
    expect(wrapper.get('[data-socket-status]').attributes('data-socket-status')).toBe('open')
    FakeWebSocket.last.emit(makeLiveEvent({ device_id: 'kas', uptime_ms: 1000 }))
    FakeWebSocket.last.emit(makeLiveEvent({ device_id: 'kas', uptime_ms: 1200 }))
    await settle()
    await wrapper.get('[data-testid=tab-live]').trigger('mousedown', { button: 0 })
    await settle()
    expect(wrapper.get('[data-testid=live-chart-heap]').attributes('data-points')).toBe('2')
    wrapper.unmount()
  })

  it('asks before making a new password; cancelling does not call the API', async () => {
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    await wrapper.get('[data-testid=new-password]').trigger('click')
    await settle()
    const dialog = document.body.querySelector('[data-testid=new-password-dialog]')
    expect(dialog?.textContent).toContain('Nieuw wachtwoord maken?')
    expect(dialog?.textContent).toContain('Het huidige wachtwoord werkt meteen niet meer')
    document.body.querySelector<HTMLElement>('[data-testid=new-password-cancel]')!.click()
    await settle()
    expect(api.post).not.toHaveBeenCalled()
    expect(document.body.querySelector('[data-testid=new-password-dialog]')).toBeNull()
    expect(wrapper.find('[data-testid=credentials]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('makes a new password after confirming and shows the credentials', async () => {
    mockGets()
    api.post.mockResolvedValue({
      data: { device_id: 'kas', mqtt_username: 'kas', mqtt_password: 'geheim-123', mqtt_uri: null },
    })
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    await wrapper.get('[data-testid=new-password]').trigger('click')
    await settle()
    document.body.querySelector<HTMLElement>('[data-testid=new-password-confirm]')!.click()
    await settle()
    expect(api.post).toHaveBeenCalledWith('/devices/kas/credentials')
    expect(wrapper.get('[data-testid=credentials-password]').text()).toBe('geheim-123')
    wrapper.unmount()
  })

  it('shows the block Koppeling and takes over a new code', async () => {
    mockGets()
    api.put.mockResolvedValue({ data: { ...DEVICE, login_code: '4821', player_id: null, mode: 'unlinked' } })
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    expect(wrapper.get('[data-testid=link-no-code]').text()).toBe('Kies een code; zet hem onder de schroefdop')
    await wrapper.get('[data-testid=link-code-input]').setValue('4821')
    await wrapper.get('[data-testid=link-code-form]').trigger('submit')
    await settle()
    expect(api.put).toHaveBeenCalledWith('/devices/kas/login-code', { login_code: '4821' })
    expect(wrapper.get('[data-testid=link-code]').text()).toBe('4821')
    wrapper.unmount()
  })

  it('shows the block Kompas with the latest heading and distance, and follows telemetry and live data', async () => {
    mockGets([telemetryWithTarget])
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    expect(wrapper.get('[data-testid=compass-heading]').text()).toBe('88°')
    expect(wrapper.get('[data-testid=compass-distance]').text()).toBe('35 m')

    FakeWebSocket.last.emit({ ...makeTargetTelemetryEvent(30), device_id: 'kas' })
    await settle()
    expect(wrapper.get('[data-testid=compass-distance]').text()).toBe('30 m')

    // Live data only overwrites what it carries.
    FakeWebSocket.last.emit(makeLiveEvent({ device_id: 'kas', data: { heading_deg: 180 } }))
    await settle()
    expect(wrapper.get('[data-testid=compass-heading]').text()).toBe('180°')
    expect(wrapper.get('[data-testid=compass-distance]').text()).toBe('30 m')

    // Telemetry without a distance (stand north, or no GPS fix): no distance any more.
    FakeWebSocket.last.emit({
      type: 'telemetry',
      device_id: 'kas',
      at: now(),
      uptime_ms: 3,
      data: telemetryHeadingOnly.data,
    })
    await settle()
    expect(wrapper.get('[data-testid=compass-heading]').text()).toBe('3°')
    expect(wrapper.get('[data-testid=compass-distance]').text()).toBe('–')

    // Other measurements leave the reading alone.
    FakeWebSocket.last.emit({ type: 'telemetry', device_id: 'kas', at: now(), uptime_ms: 4, data: { rssi: -50 } })
    await settle()
    expect(wrapper.get('[data-testid=compass-heading]').text()).toBe('3°')
    wrapper.unmount()
  })

  it('passes the outcome of a calibration and the new state of the compass to the block Kompas', async () => {
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    // A log line of another part is no outcome of the compass
    FakeWebSocket.last.emit({ type: 'log', device_id: 'kas', at: now(), level: 'info', msg: 'Kompas gekalibreerd' })
    await settle()
    expect(wrapper.find('[data-testid=compass-outcome]').exists()).toBe(false)
    FakeWebSocket.last.emit({
      type: 'log',
      device_id: 'kas',
      at: now(),
      level: 'info',
      msg: 'Kompas gekalibreerd: offset 1.0/2.0/3.0 uT, schaal 1.00/1.00/1.00 (800 metingen)',
      component: 'compass',
    })
    FakeWebSocket.last.emit({
      type: 'components',
      device_id: 'kas',
      at: now(),
      components: { compass: { state: 'ok', detail: 'gekalibreerd, niet uitgelijnd' } },
    })
    await settle()
    expect(wrapper.get('[data-testid=compass-outcome]').text()).toContain('Kalibratie gelukt')
    expect(wrapper.get('[data-testid=compass-status]').text()).toBe('Kompas: gekalibreerd, niet uitgelijnd')
    wrapper.unmount()
  })

  it('takes over a new compass stand', async () => {
    mockGets()
    api.put.mockResolvedValue({ data: { ...DEVICE, compass: compassNorth } })
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    expect(wrapper.get('[data-testid=compass-mode]').text()).toBe('Doel van de opdracht')
    wrapper.findAllComponents(SelectRoot)[0]!.vm.$emit('update:modelValue', 'north')
    await settle()
    expect(api.put).toHaveBeenCalledWith('/devices/kas/compass', { mode: 'north' })
    expect(wrapper.get('[data-testid=compass-mode]').text()).toBe('Noorden')
    wrapper.unmount()
  })

  it('sends calibrate_compass with 20 seconds through the command route', async () => {
    mockGets()
    api.post.mockResolvedValue({
      data: {
        id: 'k1',
        name: 'calibrate_compass',
        args: { seconds: 20 },
        status: 'sent',
        error: null,
        created_at: now(),
      },
    })
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    await wrapper.get('[data-testid=compass-calibrate]').trigger('click')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/devices/kas/commands', {
      name: 'calibrate_compass',
      args: { seconds: 20 },
    })
    expect(wrapper.get('[data-testid=command-status-k1]').text()).toBe('Verstuurd')
    wrapper.unmount()
  })

  it('sends align_ring start and confirm through the command route', async () => {
    mockGets()
    const sent = (step: string) => ({
      data: { id: `a-${step}`, name: 'align_ring', args: { step }, status: 'sent', error: null, created_at: now() },
    })
    api.post.mockResolvedValueOnce(sent('start')).mockResolvedValueOnce(sent('confirm'))
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas')
    await settle()
    await wrapper.get('[data-testid=compass-align-start]').trigger('click')
    await settle()
    await wrapper.get('[data-testid=compass-align-confirm]').trigger('click')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/devices/kas/commands', { name: 'align_ring', args: { step: 'start' } })
    expect(api.post).toHaveBeenCalledWith('/devices/kas/commands', { name: 'align_ring', args: { step: 'confirm' } })
    expect(wrapper.get('[data-testid=command-status-a-confirm]').text()).toBe('Verstuurd')
    wrapper.unmount()
  })

  it('disables the Live buttons while the device is offline', async () => {
    DEVICE = makeDevice({ device_id: 'kas', online: false })
    mockGets()
    const { wrapper } = await mountView(DeviceDetailView, '/apparaten/kas?tab=live')
    await settle()
    expect(wrapper.get('[data-testid=live-offline]').text()).toBe('De controller is niet verbonden')
    expect(wrapper.get('[data-testid=live-start]').attributes('disabled')).toBeDefined()
    wrapper.unmount()
  })
})
