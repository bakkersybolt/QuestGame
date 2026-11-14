import { onBeforeUnmount, onMounted, ref } from 'vue'

import { notifyUnauthorized } from '@/services/api'
import type { DeviceEvent } from '@/types/device'
import type { GameEventKind, GameEventMessage } from '@/types/metrics'
import type { OutingEvent, OutingStatus } from '@/types/outing'

const RETRY_MS = 3000
/** Close code of the backend when the session cookie is missing or expired (`WS_UNAUTHORIZED`). */
export const WS_UNAUTHORIZED = 4401

/** `connecting` until the first open, `open` while connected, `closed` after a drop (it retries) or a 4401. */
export type DeviceSocketStatus = 'connecting' | 'open' | 'closed'

/** WebSocket address of the live events, next to the REST API (same host, so the Vite proxy forwards it). */
export function streamUrl(location: Pick<Location, 'protocol' | 'host'> = window.location): string {
  const base: string = import.meta.env.VITE_API_URL || '/api/v1'
  if (/^https?:/.test(base)) return `${base.replace(/^http/, 'ws')}/devices/stream`
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${protocol}//${location.host}${base}/devices/stream`
}

/**
 * The event types of `DeviceEvent`; other types on the stream (`outing`, `game_event`, `log_chunk`) never reach
 * `onEvent`.
 */
const DEVICE_EVENT_TYPES: ReadonlySet<string> = new Set<DeviceEvent['type']>([
  'hello',
  'telemetry',
  'status',
  'info',
  'live',
  'log',
  'ack',
  'components',
  'raw',
  'diag',
])

const OUTING_STATUSES: ReadonlySet<string> = new Set<OutingStatus>(['receiving', 'closed', 'evaluated'])

function typeOf(value: unknown): string | null {
  if (typeof value !== 'object' || value === null) return null
  const type = (value as { type?: unknown }).type
  return typeof type === 'string' ? type : null
}

/** `{"type": "outing", "outing_id", "status", "chunks_received"}` (track A, after every stored chunk). */
export function isOutingEvent(value: unknown): value is OutingEvent {
  if (typeOf(value) !== 'outing') return false
  const event = value as Record<string, unknown>
  return (
    typeof event.outing_id === 'number' &&
    typeof event.status === 'string' &&
    OUTING_STATUSES.has(event.status) &&
    typeof event.chunks_received === 'number'
  )
}

const GAME_EVENT_KINDS: ReadonlySet<string> = new Set<GameEventKind>([
  'energy_changed',
  'quest_opened',
  'quest_completed',
  'quest_partial',
  'quest_cancelled',
  'message_received',
  'guardian_revealed',
  'mode_changed',
  'onboarding_reset',
])

/** `{"type": "game_event", "id", "player_id", "occurred_at", "kind", …}` (sprint 6b, after every game change). */
export function isGameEventMessage(value: unknown): value is GameEventMessage {
  if (typeOf(value) !== 'game_event') return false
  const event = value as Record<string, unknown>
  return (
    typeof event.id === 'number' &&
    typeof event.player_id === 'number' &&
    typeof event.occurred_at === 'string' &&
    typeof event.kind === 'string' &&
    GAME_EVENT_KINDS.has(event.kind)
  )
}

/** `{"type": "log_chunk", "device_id", "at", "session_id", "seq", "seconds", "duplicate"}` (log sync, every chunk). */
export interface LogChunkEvent {
  type: 'log_chunk'
  device_id: string
  at: string
  session_id: string
  seq: number
  seconds: number
  duplicate: boolean
}

export function isLogChunkEvent(value: unknown): value is LogChunkEvent {
  if (typeOf(value) !== 'log_chunk') return false
  const event = value as Record<string, unknown>
  return (
    typeof event.device_id === 'string' &&
    typeof event.session_id === 'string' &&
    typeof event.seq === 'number' &&
    typeof event.duplicate === 'boolean'
  )
}

export interface DeviceStreamOptions {
  /** Live events of outings (#6, #7). */
  onOuting?: (event: OutingEvent) => void
  /** Live game events (#12). */
  onGameEvent?: (event: GameEventMessage) => void
  /** Every stored log chunk (#12: new sensor minutes). */
  onLogChunk?: (event: LogChunkEvent) => void
  /** After the connection came back: events may have been missed meanwhile, so reload. */
  onReconnect?: () => void
}

/**
 * Live events of all devices (telemetry, status, info, log, ack, …) and of outings while the component is mounted.
 * Device events go to `onEvent`, outing events only to `options.onOuting`, game events only to
 * `options.onGameEvent`, log chunks only to `options.onLogChunk`. Reconnects by itself, except after close
 * code 4401 (not logged in): then it goes to the login screen. `connected` is false while there is no connection,
 * `brokerConnected` false when the backend has no connection to the MQTT broker; `status` is meant for
 * `data-socket-status` (tests wait for `open` instead of fixed delays).
 */
export function useDeviceStream(onEvent: (event: DeviceEvent) => void, options: DeviceStreamOptions = {}) {
  const connected = ref(false)
  const brokerConnected = ref(true)
  const status = ref<DeviceSocketStatus>('connecting')
  let socket: WebSocket | null = null
  let retry: ReturnType<typeof setTimeout> | undefined
  let stopped = false
  let wasOpen = false

  function connect(): void {
    socket = new WebSocket(streamUrl())
    socket.onopen = () => {
      connected.value = true
      status.value = 'open'
      if (wasOpen) options.onReconnect?.()
      wasOpen = true
    }
    socket.onmessage = (message: MessageEvent<string>) => {
      let event: unknown
      try {
        event = JSON.parse(message.data)
      } catch {
        return
      }
      if (isOutingEvent(event)) {
        options.onOuting?.(event)
        return
      }
      if (isGameEventMessage(event)) {
        options.onGameEvent?.(event)
        return
      }
      if (isLogChunkEvent(event)) {
        options.onLogChunk?.(event)
        return
      }
      const type = typeOf(event)
      if (type === null || !DEVICE_EVENT_TYPES.has(type)) return
      const deviceEvent = event as DeviceEvent
      if (deviceEvent.type === 'hello') brokerConnected.value = deviceEvent.broker_connected
      onEvent(deviceEvent)
    }
    socket.onclose = (event: Pick<CloseEvent, 'code'>) => {
      connected.value = false
      status.value = 'closed'
      if (stopped) return
      if (event.code === WS_UNAUTHORIZED) {
        stopped = true
        notifyUnauthorized()
        return
      }
      retry = setTimeout(connect, RETRY_MS)
    }
  }

  onMounted(connect)
  onBeforeUnmount(() => {
    stopped = true
    clearTimeout(retry)
    socket?.close()
  })

  return { connected, brokerConnected, status }
}
