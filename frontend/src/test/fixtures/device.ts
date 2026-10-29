/**
 * Devices and their live events for tests, typed with `@/types/device`. The same shapes as the backend
 * (`backend/app/schemas/device.py`, `backend/app/iot/handlers.py`) and `info_payload`/`live_payload` in
 * `backend/tests/factories.py`: a FireBeetle that started normally and streams heap, PSRAM, RSSI and chip temperature.
 */
import type { Device, DeviceCommand, InfoEvent, LiveEvent } from '@/types'

export const AT = '2026-10-29T12:00:00Z'

export function makeDevice(overrides: Partial<Device> = {}): Device {
  return {
    device_id: 'firebeetle',
    name: 'FireBeetle',
    online: true,
    last_seen_at: AT,
    firmware: '0.1.0',
    board: 'firebeetle2-esp32s3',
    ip: '192.168.1.42',
    reset_reason: 'power_on',
    created_at: AT,
    ...overrides,
  }
}

/** A command as `POST /devices/{id}/commands` returns it (sent, no ack yet); a ping by default. */
export function makeCommand(overrides: Partial<DeviceCommand> = {}): DeviceCommand {
  return {
    id: 'c1',
    name: 'ping',
    args: {},
    status: 'sent',
    error: null,
    created_at: AT,
    acked_at: null,
    latency_ms: null,
    ...overrides,
  }
}

/** One message of a running `live` stream on `/devices/stream`. */
export function makeLiveEvent(overrides: Partial<Omit<LiveEvent, 'type'>> = {}): LiveEvent {
  return {
    type: 'live',
    device_id: 'firebeetle',
    at: AT,
    uptime_ms: 12_000,
    data: { heap: 251_234, psram_free: 8_123_456, rssi: -61, chip_temp_c: 40.5 },
    ...overrides,
  }
}

/** The `info` event after connecting; `reset_reason: 'ota_rollback'` for the rollback warning. */
export function makeInfoEvent(overrides: Partial<Omit<InfoEvent, 'type'>> = {}): InfoEvent {
  return {
    type: 'info',
    device_id: 'firebeetle',
    at: AT,
    firmware: '0.1.0',
    board: 'firebeetle2-esp32s3',
    ip: '192.168.1.42',
    reset_reason: 'power_on',
    ...overrides,
  }
}
