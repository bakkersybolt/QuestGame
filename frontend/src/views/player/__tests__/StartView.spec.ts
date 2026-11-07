import { describe, expect, it } from 'vitest'

import { authOn } from '@/test/fixtures/auth'
import { mountView, setAuthState } from '@/test/helpers'
import StartView from '@/views/player/StartView.vue'

describe('StartView (/start)', () => {
  it('asks to scan the QR code and links to the admin login', async () => {
    const { wrapper } = await mountView(StartView, '/start', () => setAuthState(authOn))
    expect(wrapper.get('h1').text()).toBe('Scan de QR-code op je communicator')
    expect(wrapper.get('[data-testid=start-admin-link]').attributes('href')).toBe('/inloggen')
    expect(wrapper.get('[data-testid=communicator-figure]').attributes('data-mode')).toBe('unlinked')
    wrapper.unmount()
  })
})
