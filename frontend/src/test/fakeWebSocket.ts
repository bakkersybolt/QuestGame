import { vi } from 'vitest'

import type { LogChunkEvent } from '@/composables/useDeviceStream'
import type { DeviceEvent } from '@/types/device'
import type { GameEventMessage } from '@/types/metrics'
import type { OutingEvent } from '@/types/outing'

/**
 * A WebSocket for tests: `installFakeWebSocket()` replaces the global one; `FakeWebSocket.last` is the newest
 * socket, `emit(event)` delivers a live event to it (a device, an outing or a game event), `emitRaw(data)` any text
 * (an unknown type, invalid JSON).
 */
export class FakeWebSocket {
  static instances: FakeWebSocket[] = []
  static get last(): FakeWebSocket {
    const socket = FakeWebSocket.instances.at(-1)
    if (!socket) throw new Error('no WebSocket was opened')
    return socket
  }

  onopen: (() => void) | null = null
  onmessage: ((message: { data: string }) => void) | null = null
  onclose: ((event: { code: number }) => void) | null = null
  closed = false

  constructor(public url: string) {
    FakeWebSocket.instances.push(this)
  }

  open(): void {
    this.onopen?.()
  }

  emit(event: DeviceEvent | OutingEvent | GameEventMessage | LogChunkEvent): void {
    this.emitRaw(JSON.stringify(event))
  }

  emitRaw(data: string): void {
    this.onmessage?.({ data })
  }

  /** Closes the socket; `code` as the server would send it (4401 = not logged in). */
  close(code = 1000): void {
    this.closed = true
    this.onclose?.({ code })
  }
}

export function installFakeWebSocket(): void {
  FakeWebSocket.instances = []
  vi.stubGlobal('WebSocket', FakeWebSocket)
}
