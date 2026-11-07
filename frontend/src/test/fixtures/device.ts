/**
 * Devices and their live events for tests, typed with `@/types/device`. The same shapes as the backend
 * (`backend/app/schemas/device.py`, `backend/app/iot/handlers.py`) and `info_payload`/`live_payload` in
 * `backend/tests/factories.py`: a FireBeetle that started normally and streams heap, PSRAM, RSSI and chip temperature.
 */
import type { Components, Device, DeviceCommand, InfoEvent, LiveEvent, RawMessage } from '@/types'

/** A time in a REST response (Pydantic writes UTC with `Z`). */
export const AT = '2026-10-29T12:00:00Z'
/** The same time in a socket event (`handlers.py` uses `datetime.isoformat()`, so `+00:00`). */
export const EVENT_AT = '2026-10-29T12:00:00+00:00'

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
    components: null,
    components_at: null,
    // A new device: compass on the quest, but no open quest to a place (`build_compass_state`)
    compass: { mode: 'quest', target: null },
    created_at: AT,
    ...overrides,
  }
}

/** The parts as the test set reported them on 2026-11-03 (`components_payload` in `backend/tests/factories.py`). */
export function makeComponents(overrides: Components = {}): Components {
  return {
    imu: { state: 'ok', detail: 'LSM6DS3TR-C' },
    compass: { state: 'ok', detail: 'LIS3MDL' },
    climate: { state: 'ok', detail: 'SHT41' },
    gps: { state: 'ok', detail: 'L76K' },
    battery: { state: 'ok', detail: 'MAX17048' },
    camera: { state: 'missing', detail: 'geen antwoord op 0x30 (flex-kabel?)' },
    storage: { state: 'missing', detail: 'geen kaart (of breakout niet gevonden)' },
    microphone: { state: 'ok', detail: 'SPM1423' },
    speaker: { state: 'unchecked', detail: 'test met test_speaker' },
    led_ring: { state: 'unchecked', detail: 'test met test_led_ring' },
    keypad: { state: 'unchecked', detail: null },
    button: { state: 'ok', detail: null },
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
    at: EVENT_AT,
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
    at: EVENT_AT,
    firmware: '0.1.0',
    board: 'firebeetle2-esp32s3',
    ip: '192.168.1.42',
    reset_reason: 'power_on',
    ...overrides,
  }
}

let rawSeq = 0

/** A raw message as the journal of the backend gives it (`GET /devices/{id}/messages`, event `raw`). */
export function makeRaw(
  kind: string,
  parsed: Record<string, unknown>,
  overrides: Partial<RawMessage> = {},
): RawMessage {
  rawSeq += 1
  const raw = JSON.stringify(parsed)
  return {
    seq: rawSeq,
    at: AT,
    device_id: 'firebeetle',
    direction: kind === 'cmd' ? 'out' : 'in',
    topic: `devices/firebeetle/${kind}`,
    kind,
    size: raw.length,
    raw,
    parsed: { v: 1, ...parsed },
    valid: true,
    error: null,
    ...overrides,
  }
}
