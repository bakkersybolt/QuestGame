import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import { useAuthStore } from '@/stores/auth'
import { mockedApi } from '@/test/api'
import { authOff, authOn, loggedIn, playerLoggedIn } from '@/test/fixtures/auth'
import { httpError } from '@/test/helpers'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

describe('auth store', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('asks /auth/me once per session, also for parallel calls', async () => {
    api.get.mockResolvedValue({ data: loggedIn })
    const auth = useAuthStore()
    await Promise.all([auth.check(), auth.check()])
    await auth.check()
    expect(api.get).toHaveBeenCalledTimes(1)
    expect(api.get).toHaveBeenCalledWith('/auth/me')
    expect([auth.checked, auth.authenticated, auth.authEnabled]).toEqual([true, true, true])
  })

  it.each([
    ['login on, no cookie', authOn, false, true],
    ['login off', authOff, true, false],
  ])('takes over the state: %s', async (_name, status, authenticated, authEnabled) => {
    api.get.mockResolvedValue({ data: status })
    const auth = useAuthStore()
    await auth.check()
    expect(auth.authenticated).toBe(authenticated)
    expect(auth.authEnabled).toBe(authEnabled)
  })

  it('asks again when the backend could not be reached', async () => {
    api.get.mockRejectedValueOnce(httpError(502)).mockResolvedValueOnce({ data: authOn })
    const auth = useAuthStore()
    await auth.check()
    expect(auth.checked).toBe(false)
    await auth.check()
    expect(auth.checked).toBe(true)
    expect(api.get).toHaveBeenCalledTimes(2)
  })

  it('logs in and out', async () => {
    api.post.mockResolvedValue({})
    const auth = useAuthStore()
    await auth.login('geheim')
    expect(api.post).toHaveBeenCalledWith('/auth/login', { password: 'geheim' })
    expect(auth.authenticated).toBe(true)
    await auth.logout()
    expect(api.post).toHaveBeenLastCalledWith('/auth/logout')
    expect(auth.authenticated).toBe(false)
  })

  it('takes over the role', async () => {
    api.get.mockResolvedValue({ data: playerLoggedIn })
    const auth = useAuthStore()
    await auth.check()
    expect(auth.role).toBe('player')
  })

  it('logs in as the player with the code of the communicator', async () => {
    api.post.mockResolvedValue({})
    const auth = useAuthStore()
    await auth.playerLogin('comm-1', '3751')
    expect(api.post).toHaveBeenCalledWith('/auth/player-login', { device_id: 'comm-1', code: '3751' })
    expect([auth.authenticated, auth.role, auth.checked]).toEqual([true, 'player', true])
  })

  it('passes a failed player login on to the screen', async () => {
    api.post.mockRejectedValue(httpError(401, 'Code onjuist'))
    const auth = useAuthStore()
    await expect(auth.playerLogin('comm-1', '0000')).rejects.toThrow()
    expect(auth.role).toBeNull()
  })

  it('is the admin again after logging out with login off', async () => {
    api.post.mockResolvedValue({})
    const auth = useAuthStore()
    auth.apply({ ...authOff, role: 'player' })
    await auth.logout()
    expect([auth.authenticated, auth.role]).toEqual([true, 'admin'])
  })

  it('has the admin role after the password login', async () => {
    api.post.mockResolvedValue({})
    const auth = useAuthStore()
    await auth.login('geheim')
    expect(auth.role).toBe('admin')
    await auth.logout()
    expect(auth.role).toBeNull()
  })

  it('passes a failed login on to the screen', async () => {
    api.post.mockRejectedValue(httpError(401, 'Wachtwoord onjuist'))
    const auth = useAuthStore()
    await expect(auth.login('fout')).rejects.toMatchObject({ response: { status: 401 } })
    expect(auth.authenticated).toBe(false)
  })
})
