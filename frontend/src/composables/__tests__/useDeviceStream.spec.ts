import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'
import { mount } from '@vue/test-utils'

import { streamUrl, useDeviceStream } from '@/composables/useDeviceStream'
import { setUnauthorizedHandler } from '@/services/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'
import type { DeviceEvent } from '@/types/device'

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

  function mountStream(onEvent: (event: DeviceEvent) => void) {
    let state!: ReturnType<typeof useDeviceStream>
    const Comp = defineComponent({
      setup() {
        state = useDeviceStream(onEvent)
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
})
