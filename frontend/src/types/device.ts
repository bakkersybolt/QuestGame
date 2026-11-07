/**
 * Devices (ESP32's) as the backend returns them (`/api/v1/devices`, `backend/app/schemas/device.py`), and the live
 * events of `/api/v1/devices/stream` (`backend/app/iot/handlers.py`; `live` is passed on, never stored). The messages
 * themselves are in `contract/messages.json`.
 */
import type { components } from './schema'

type Schemas = components['schemas']

/**
 * Reason of the last start (`info.reset_reason`, `reset_reasons` in `contract/messages.json`). The backend passes the
 * string on as is: treat a value outside this list as `unknown`.
 */
export type ResetReason =
  'power_on' | 'software' | 'panic' | 'watchdog' | 'brownout' | 'deep_sleep' | 'ota_rollback' | 'unknown'

/** The parts of the controller (`component_ids` in `contract/messages.json`), in the order the app shows them. */
export const COMPONENT_IDS = [
  'imu',
  'compass',
  'climate',
  'gps',
  'battery',
  'camera',
  'storage',
  'microphone',
  'speaker',
  'led_ring',
  'keypad',
  'button',
] as const
export type ComponentId = (typeof COMPONENT_IDS)[number]

/**
 * State of a part (`component_states`): `unchecked` = it cannot check itself (output or button), `disabled` = turned
 * off in the firmware. The backend passes
 * the string on as is: treat a value outside this list as unknown.
 */
export type ComponentStateName = 'ok' | 'missing' | 'error' | 'unchecked' | 'disabled'

export interface ComponentState {
  state: ComponentStateName | string
  /** Explanation, e.g. the cause with `missing`/`error`. */
  detail?: string | null
}

/** From the last `components` message; keys are `ComponentId`s (newer firmware may send more). */
export type Components = Record<string, ComponentState>

export interface Device {
  device_id: string
  name: string
  online: boolean
  last_seen_at: string | null
  firmware: string | null
  board: string | null
  /** From the last `info` message; null until a device with newer firmware has connected. */
  ip: string | null
  reset_reason: ResetReason | null
  /** Null until a controller with firmware 0.3.0 or newer has connected. */
  components?: Components | null
  components_at?: string | null
  /** Onboarding (sprint 5): the 4-digit code (null = none chosen yet), the linked player and the head. */
  login_code?: string | null
  player_id?: number | null
  mode?: DeviceMode
  /** Compass on the led ring (sprint 5b): the chosen mode and, with `quest`, the target of the open quest. */
  compass: CompassState
  created_at: string
}

/**
 * What the led ring shows as a compass needle, chosen on #9: `off`, `north`, or `quest` (towards the place of the open
 * quest of the player; without such a quest the ring shows the head).
 */
export type CompassMode = Schemas['CompassMode']
/** The target with `quest`: the open go_to_place quest and its place (no coordinates in the app). */
export type CompassTarget = Schemas['CompassTarget']
/** `target` is null unless the mode is `quest` and the player has an open quest to a place. */
export type CompassState = Schemas['CompassState']
/** PUT /devices/{id}/compass. */
export type CompassUpdate = Schemas['CompassUpdate']

/** The state of a communicator for its head and voice (`modes` in `contract/messages.json`). */
export type DeviceMode = 'unlinked' | 'low_energy' | 'connected'

/** PUT /devices/{id}/login-code: exactly 4 digits, or null to clear it. */
export interface LoginCodeUpdate {
  login_code: string | null
}

/** Shown once after creating a device or a new password; the backend does not keep the password. */
export interface DeviceCredentials {
  device_id: string
  mqtt_username: string
  mqtt_password: string
  mqtt_uri: string
}

export interface DeviceCreated extends Device {
  credentials: DeviceCredentials
}

export type Measurement = number | string | boolean

export interface TelemetryPoint {
  received_at: string
  uptime_ms: number
  data: Record<string, Measurement>
}

export type CommandStatus = 'sent' | 'acked' | 'failed'

export interface DeviceCommand {
  id: string
  name: string
  args: Record<string, unknown>
  status: CommandStatus
  error: string | null
  created_at: string
  acked_at: string | null
  /** `acked_at - created_at` in ms (computed by the backend); null without an ack. A `ping` measures this. */
  latency_ms: number | null
}

/** One argument of a command, as JSON schema (from Pydantic). */
export interface CommandArg {
  type?: string
  title?: string
  minimum?: number
  maximum?: number
  default?: number | string
  /** A choice (e.g. the part of `diag`): shown as a list. */
  enum?: string[]
}

/** `/api/v1/contract`: which commands exist and their arguments. */
export interface Contract {
  version: number
  commands: Record<string, { properties?: Record<string, CommandArg> }>
}

export type LogLevel = 'debug' | 'info' | 'warn' | 'error'

interface EventBase {
  device_id: string
  at: string
}

export type DeviceEvent =
  | { type: 'hello'; broker_connected: boolean }
  | (EventBase & { type: 'telemetry'; uptime_ms: number; data: Record<string, Measurement> })
  | (EventBase & { type: 'status'; state: 'online' | 'offline' })
  | (EventBase & {
      type: 'info'
      firmware: string
      board: string
      /** Optional in the contract: older firmware does not send them. */
      ip?: string | null
      reset_reason?: ResetReason | null
    })
  | (EventBase & { type: 'live'; uptime_ms: number; data: Record<string, Measurement> })
  | (EventBase & { type: 'log'; level: LogLevel; msg: string; component?: string | null })
  | (EventBase & { type: 'ack'; command_id: string; name: string; ok: boolean; error: string | null })
  | (EventBase & { type: 'components'; components: Components })
  | ({ type: 'raw' } & RawMessage)
  | (EventBase & { type: 'diag'; component: string; uptime_ms: number; data: Record<string, unknown> })

export type LiveEvent = Extract<DeviceEvent, { type: 'live' }>
export type InfoEvent = Extract<DeviceEvent, { type: 'info' }>

/** One raw MQTT message from the journal of the backend (`/devices/{id}/messages`, live as event `raw`). */
export interface RawMessage {
  seq: number
  at: string
  device_id: string
  /** in = from the controller, out = to the controller */
  direction: 'in' | 'out'
  topic: string
  kind: string | null
  size: number
  raw: string
  /** The JSON of the payload, also when the contract rejects it; null if it is no JSON. */
  parsed: unknown
  valid: boolean
  error: string | null
}
