import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { mount } from '@vue/test-utils'

import {
  type DeviceStreamOptions,
  type LogChunkEvent,
  isGameEventMessage,
  isOutingEvent,
  streamUrl,
  useDeviceStream,
} from '@/composables/useDeviceStream'
import { setUnauthorizedHandler } from '@/services/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import type { DeviceEvent } from '@/types/device'
import { liveGameEvent } from '@/test/fixtures/metrics'
import type { GameEventMessage } from '@/types/metrics'
import type { OutingEvent } from '@/types/outing'

describe('streamUrl', () => {
  it('uses the page host and ws/wss', () => {
    expect(streamUrl({ protocol: 'http:', host: 'localhost:5200' })).toBe('ws://localhost:5200/api/v1/devices/stream')
    expect(streamUrl({ protocol: 'https:', host: 'app.nl' })).toBe('wss://app.nl/api/v1/devices/stream')
  })
})

describe('useDeviceStream', () => {
  beforeEach(() => {
    installFakeWebSocket()
    vi.useFakeTimers()
  })
  afterEach(() => vi.useRealTimers())

  function mountStream(onEvent: (event: DeviceEvent) => void, options: DeviceStreamOptions = {}) {
    let state!: ReturnType<typeof useDeviceStream>
    const Comp = defineComponent({
      setup() {
        state = useDeviceStream(onEvent, options)
        return () => h('div')
      },
    })
    const wrapper = mount(Comp)
    return { wrapper, state }
  }

  it('passes events on and tracks the broker state from hello', () => {
    const events: DeviceEvent[] = []
    const { wrapper, state } = mountStream((e) => events.push(e))
    FakeWebSocket.last.open()
    FakeWebSocket.last.emit({ type: 'hello', broker_connected: false })
    expect(state.connected.value).toBe(true)
    expect(state.brokerConnected.value).toBe(false)
    expect(events).toHaveLength(1)
    wrapper.unmount()
  })

  it('reconnects after the connection drops, but not after unmount', () => {
    const { wrapper } = mountStream(() => {})
    FakeWebSocket.last.close()
    vi.advanceTimersByTime(3000)
    expect(FakeWebSocket.instances).toHaveLength(2)
    wrapper.unmount()
    vi.advanceTimersByTime(10000)
    expect(FakeWebSocket.instances).toHaveLength(2)
  })

  it('stops and goes to the login screen after close code 4401', () => {
    const unauthorized = vi.fn()
    setUnauthorizedHandler(unauthorized)
    const { wrapper } = mountStream(() => {})
    FakeWebSocket.last.close(4401)
    vi.advanceTimersByTime(10000)
    expect(FakeWebSocket.instances).toHaveLength(1)
    expect(unauthorized).toHaveBeenCalledTimes(1)
    wrapper.unmount()
    setUnauthorizedHandler(null)
  })

  it('sends outing events only to onOuting and drops unknown types', () => {
    const events: DeviceEvent[] = []
    const outings: OutingEvent[] = []
    const { wrapper } = mountStream((e) => events.push(e), { onOuting: (e) => outings.push(e) })
    const socket = FakeWebSocket.last
    socket.open()
    const outing: OutingEvent = {
      type: 'outing',
      device_id: 'comm-1',
      outing_id: 5,
      status: 'receiving',
      chunks_received: 13,
    }
    socket.emit(outing)
    socket.emitRaw(JSON.stringify({ type: 'log_chunk', device_id: 'comm-1', seq: 3 }))
    socket.emitRaw('not json')
    expect(outings).toEqual([outing])
    expect(events).toHaveLength(0)
    wrapper.unmount()
  })

  it('sends game events only to onGameEvent', () => {
    const events: DeviceEvent[] = []
    const games: GameEventMessage[] = []
    const outings: OutingEvent[] = []
    const { wrapper } = mountStream((e) => events.push(e), {
      onGameEvent: (e) => games.push(e),
      onOuting: (e) => outings.push(e),
    })
    const socket = FakeWebSocket.last
    socket.open()
    socket.emit(liveGameEvent)
    socket.emitRaw(JSON.stringify({ ...liveGameEvent, kind: 'unknown_kind' }))
    expect(games).toEqual([liveGameEvent])
    expect(events).toHaveLength(0)
    expect(outings).toHaveLength(0)
    wrapper.unmount()
  })

  it('sends log chunks only to onLogChunk', () => {
    const events: DeviceEvent[] = []
    const chunks: LogChunkEvent[] = []
    const { wrapper } = mountStream((e) => events.push(e), { onLogChunk: (e) => chunks.push(e) })
    const socket = FakeWebSocket.last
    socket.open()
    const chunk: LogChunkEvent = {
      type: 'log_chunk',
      device_id: 'comm-1',
      at: '2026-11-07T14:30:00Z',
      session_id: '3f9a1c2e',
      seq: 4,
      seconds: 60,
      duplicate: false,
    }
    socket.emit(chunk)
    socket.emitRaw(JSON.stringify({ type: 'log_chunk', device_id: 'comm-1' }))
    expect(chunks).toEqual([chunk])
    expect(events).toHaveLength(0)
    wrapper.unmount()
  })

  it('tracks the socket status and calls onReconnect after a reconnect', () => {
    const onReconnect = vi.fn()
    const { wrapper, state } = mountStream(() => {}, { onReconnect })
    expect(state.status.value).toBe('connecting')
    FakeWebSocket.last.open()
    expect(state.status.value).toBe('open')
    expect(onReconnect).not.toHaveBeenCalled()
    FakeWebSocket.last.close()
    expect(state.status.value).toBe('closed')
    vi.advanceTimersByTime(3000)
    FakeWebSocket.last.open()
    expect(onReconnect).toHaveBeenCalledTimes(1)
    wrapper.unmount()
  })
})

describe('isOutingEvent', () => {
  it('accepts only complete outing events', () => {
    expect(
      isOutingEvent({ type: 'outing', device_id: 'comm-1', outing_id: 1, status: 'closed', chunks_received: 2 }),
    ).toBe(true)
    expect(
      isOutingEvent({ type: 'outing', device_id: 'comm-1', outing_id: 1, status: 'open', chunks_received: 2 }),
    ).toBe(false)
    expect(
      isOutingEvent({ type: 'outing', device_id: 'comm-1', outing_id: '1', status: 'closed', chunks_received: 2 }),
    ).toBe(false)
    expect(isOutingEvent(null)).toBe(false)
  })
})

describe('isGameEventMessage', () => {
  it('needs id, player_id, occurred_at and a known kind', () => {
    expect(isGameEventMessage(liveGameEvent)).toBe(true)
    expect(isGameEventMessage({ ...liveGameEvent, id: '8' })).toBe(false)
    expect(isGameEventMessage({ ...liveGameEvent, type: 'outing' })).toBe(false)
    expect(isGameEventMessage(null)).toBe(false)
  })
})
