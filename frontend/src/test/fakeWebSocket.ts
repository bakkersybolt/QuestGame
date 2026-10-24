import { vi } from 'vitest'

import type { DeviceEvent } from '@/types/device'

/**
 * A WebSocket for tests: `installFakeWebSocket()` replaces the global one; `FakeWebSocket.last` is the newest
 * socket, `emit(event)` delivers a live event to it.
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
  onclose: (() => void) | null = null
  closed = false

  constructor(public url: string) {
    FakeWebSocket.instances.push(this)
  }

  open(): void {
    this.onopen?.()
  }

  emit(event: DeviceEvent): void {
    this.onmessage?.({ data: JSON.stringify(event) })
  }

  close(): void {
    this.closed = true
    this.onclose?.()
  }
}

export function installFakeWebSocket(): void {
  FakeWebSocket.instances = []
  vi.stubGlobal('WebSocket', FakeWebSocket)
}
