import { onBeforeUnmount, onMounted, ref } from 'vue'

import { WS_UNAUTHORIZED } from '@/composables/useDeviceStream'
import { notifyUnauthorized } from '@/services/api'
import type { ConsoleEvent } from '@/types'

const RETRY_MS = 3000

/** `connecting` until the first open, `open` while connected, `closed` after a drop (it retries) or a 4401. */
export type SocketStatus = 'connecting' | 'open' | 'closed'

/** WebSocket address of the console signal, next to the REST API (same host, so the Vite proxy forwards it). */
export function consoleStreamUrl(location: Pick<Location, 'protocol' | 'host'> = window.location): string {
  const base: string = import.meta.env.VITE_API_URL || '/api/v1'
  if (/^https?:/.test(base)) return `${base.replace(/^http/, 'ws')}/console/stream`
  const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${protocol}//${location.host}${base}/console/stream`
}

function isConsoleEvent(value: unknown): value is ConsoleEvent {
  return typeof value === 'object' && value !== null && (value as { type?: unknown }).type === 'console'
}

/**
 * The live signal of #2 while the component is mounted: calls `onChange` on every `{"type": "console"}`, and also
 * after a reconnect (signals may have been missed meanwhile). Reconnects by itself, except after close code 4401
 * (no valid cookie): then `notifyUnauthorized` sends the player to `/start`.
 */
export function useConsoleStream(onChange: () => void) {
  const status = ref<SocketStatus>('connecting')
  let socket: WebSocket | null = null
  let retry: ReturnType<typeof setTimeout> | undefined
  let stopped = false
  let wasOpen = false

  function connect(): void {
    socket = new WebSocket(consoleStreamUrl())
    socket.onopen = () => {
      status.value = 'open'
      if (wasOpen) onChange()
      wasOpen = true
    }
    socket.onmessage = (message: MessageEvent<string>) => {
      let event: unknown
      try {
        event = JSON.parse(message.data)
      } catch {
        return
      }
      if (isConsoleEvent(event)) onChange()
    }
    socket.onclose = (event: Pick<CloseEvent, 'code'>) => {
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

  return { status }
}
