import { onBeforeUnmount, onMounted, ref } from 'vue'

import { notifyUnauthorized } from '@/services/api'
import type { DeviceEvent } from '@/types/device'

const RETRY_MS = 3000
/** Close code of the backend when the session cookie is missing or expired (`WS_UNAUTHORIZED`). */
export const WS_UNAUTHORIZED = 4401

/** WebSocket address of the live events, next to the REST API (same host, so the Vite proxy forwards it). */
export function streamUrl(location: Pick<Location, 'protocol' | 'host'> = window.location): string {
  const base: string = import.meta.env.VITE_API_URL || '/api/v1'
  if (/^https?:/.test(base)) return `${base.replace(/^http/, 'ws')}/devices/stream`
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${protocol}//${location.host}${base}/devices/stream`
}

/**
 * Live events of all devices (telemetry, status, info, log, ack) while the component is mounted.
 * Reconnects by itself, except after close code 4401 (not logged in): then it goes to the login screen.
 * `connected` is false while there is no connection, `brokerConnected` false when the
 * backend has no connection to the MQTT broker.
 */
export function useDeviceStream(onEvent: (event: DeviceEvent) => void) {
  const connected = ref(false)
  const brokerConnected = ref(true)
  let socket: WebSocket | null = null
  let retry: ReturnType<typeof setTimeout> | undefined
  let stopped = false

  function connect(): void {
    socket = new WebSocket(streamUrl())
    socket.onopen = () => {
      connected.value = true
    }
    socket.onmessage = (message: MessageEvent<string>) => {
      let event: DeviceEvent
      try {
        event = JSON.parse(message.data) as DeviceEvent
      } catch {
        return
      }
      if (event.type === 'hello') brokerConnected.value = event.broker_connected
      onEvent(event)
    }
    socket.onclose = (event: Pick<CloseEvent, 'code'>) => {
      connected.value = false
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

  return { connected, brokerConnected }
}
