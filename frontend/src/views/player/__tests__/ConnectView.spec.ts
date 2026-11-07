import type { VueWrapper } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { useAuthStore } from '@/stores/auth'
import { mockedApi } from '@/test/api'
import { authOn } from '@/test/fixtures/auth'
import { httpError, mountView, setAuthState, settle } from '@/test/helpers'
import ConnectView from '@/views/player/ConnectView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

async function mountConnect() {
  return mountView(ConnectView, '/c/comm-1', () => setAuthState(authOn))
}

async function tap(wrapper: VueWrapper, code: string): Promise<void> {
  for (const digit of code) await wrapper.get(`[data-testid=key-${digit}]`).trigger('click')
}

function boxes(wrapper: VueWrapper): string[] {
  return wrapper.findAll('[data-testid=code-box]').map((b) => b.text())
}

describe('ConnectView (#10)', () => {
  afterEach(() => {
    vi.resetAllMocks()
    vi.useRealTimers()
  })

  it('shows the communicator, the explanation and an empty code', async () => {
    const { wrapper } = await mountConnect()
    expect(wrapper.text()).toContain('Communicator gevonden')
    expect(wrapper.text()).toContain('Draai de schroefdop eraf.')
    expect(wrapper.text()).toContain('Geen code? Vraag het aan wie je communicator bewaart.')
    expect(wrapper.text()).toContain('Niet verbonden')
    expect(wrapper.get('[data-testid=communicator-figure]').attributes('data-mode')).toBe('unlinked')
    expect(boxes(wrapper)).toEqual(['', '', '', ''])
    expect(wrapper.get('[data-testid=connect-submit]').attributes('disabled')).toBeDefined()
    wrapper.unmount()
  })

  it('fills the boxes with the keypad, "Wis" removes the last digit', async () => {
    const { wrapper } = await mountConnect()
    await tap(wrapper, '375')
    expect(boxes(wrapper)).toEqual(['3', '7', '5', ''])
    await wrapper.get('[data-testid=key-erase]').trigger('click')
    expect(boxes(wrapper)).toEqual(['3', '7', '', ''])
    await tap(wrapper, '519')
    expect(boxes(wrapper)).toEqual(['3', '7', '5', '1'])
    expect(wrapper.get('[data-testid=connect-submit]').attributes('disabled')).toBeUndefined()
    wrapper.unmount()
  })

  it('takes digits, Backspace and Enter from the keyboard', async () => {
    api.post.mockResolvedValue({})
    const { wrapper } = await mountConnect()
    for (const key of ['3', '7', '9', 'Backspace', '5', '1']) {
      window.dispatchEvent(new KeyboardEvent('keydown', { key }))
    }
    await settle()
    expect(boxes(wrapper)).toEqual(['3', '7', '5', '1'])
    window.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter' }))
    await settle()
    expect(api.post).toHaveBeenCalledWith('/auth/player-login', { device_id: 'comm-1', code: '3751' })
    wrapper.unmount()
  })

  it('logs in as the player and goes to #2', async () => {
    api.post.mockResolvedValue({})
    const { wrapper, router } = await mountConnect()
    await tap(wrapper, '3751')
    await wrapper.get('[data-testid=connect-submit]').trigger('click')
    await settle()
    expect(api.post).toHaveBeenCalledWith('/auth/player-login', { device_id: 'comm-1', code: '3751' })
    expect(useAuthStore().role).toBe('player')
    expect(router.currentRoute.value.name).toBe('console')
    wrapper.unmount()
  })

  it('shakes and empties the boxes on a wrong code (401), without text', async () => {
    api.post.mockRejectedValue(httpError(401, 'Wrong code'))
    const { wrapper, router } = await mountConnect()
    await tap(wrapper, '1111')
    await wrapper.get('[data-testid=connect-submit]').trigger('click')
    await settle()
    expect(wrapper.get('[data-testid=code-boxes]').attributes('data-shaking')).toBe('true')
    expect(boxes(wrapper)).toEqual(['', '', '', ''])
    expect(wrapper.find('[data-testid=connect-error]').exists()).toBe(false)
    expect(router.currentRoute.value.name).toBe('player-connect')
    wrapper.unmount()
  })

  it.each([
    [404, 'Deze communicator kennen we niet. Vraag het aan wie je communicator bewaart.'],
    [429, 'Wacht even en probeer het opnieuw'],
  ])('shows the text of the error code table on a %i, never the backend detail', async (status, text) => {
    api.post.mockRejectedValue(httpError(status, 'English detail'))
    const { wrapper } = await mountConnect()
    await tap(wrapper, '1234')
    await wrapper.get('[data-testid=connect-submit]').trigger('click')
    await settle()
    expect(wrapper.get('[data-testid=connect-error]').text()).toBe(text)
    expect(wrapper.text()).not.toContain('English detail')
    expect(boxes(wrapper)).toEqual(['', '', '', ''])
    // Typing again clears the message.
    await tap(wrapper, '1')
    expect(wrapper.find('[data-testid=connect-error]').exists()).toBe(false)
    wrapper.unmount()
  })
})
