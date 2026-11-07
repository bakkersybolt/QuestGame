import { mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { defineComponent, h } from 'vue'

import { consoleStreamUrl, useConsoleStream } from '@/composables/useConsoleStream'
import { setUnauthorizedHandler } from '@/services/api'
import { FakeWebSocket, installFakeWebSocket } from '@/test/fakeWebSocket'

function send(data: string): void {
  FakeWebSocket.last.onmessage?.({ data })
}

describe('consoleStreamUrl', () => {
  it('uses the page host and ws/wss', () => {
    expect(consoleStreamUrl({ protocol: 'http:', host: 'localhost:5300' })).toBe(
      'ws://localhost:5300/api/v1/console/stream',
    )
    expect(consoleStreamUrl({ protocol: 'https:', host: 'app.nl' })).toBe('wss://app.nl/api/v1/console/stream')
  })
})

describe('useConsoleStream', () => {
  beforeEach(() => {
    installFakeWebSocket()
    vi.useFakeTimers()
  })
  afterEach(() => vi.useRealTimers())

  function mountStream(onChange: () => void) {
    let state!: ReturnType<typeof useConsoleStream>
    const Comp = defineComponent({
      setup() {
        state = useConsoleStream(onChange)
        return () => h('div')
      },
    })
    return { wrapper: mount(Comp), state }
  }

  it('calls onChange on {"type": "console"} only', () => {
    const onChange = vi.fn()
    const { wrapper, state } = mountStream(onChange)
    expect(state.status.value).toBe('connecting')
    FakeWebSocket.last.open()
    expect(state.status.value).toBe('open')
    expect(onChange).not.toHaveBeenCalled()
    send(JSON.stringify({ type: 'console' }))
    send(JSON.stringify({ type: 'other' }))
    send('not json')
    expect(onChange).toHaveBeenCalledTimes(1)
    wrapper.unmount()
  })

  it('reconnects after a drop and fetches again once it is back', () => {
    const onChange = vi.fn()
    const { wrapper, state } = mountStream(onChange)
    FakeWebSocket.last.open()
    FakeWebSocket.last.close(1006)
    expect(state.status.value).toBe('closed')
    vi.advanceTimersByTime(3000)
    expect(FakeWebSocket.instances).toHaveLength(2)
    FakeWebSocket.last.open()
    expect(onChange).toHaveBeenCalledTimes(1)
    wrapper.unmount()
    vi.advanceTimersByTime(10000)
    expect(FakeWebSocket.instances).toHaveLength(2)
  })

  it('stops and reports the session after close code 4401', () => {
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
