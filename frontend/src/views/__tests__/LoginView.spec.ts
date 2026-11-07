import { AxiosError } from 'axios'
import { describe, expect, it, vi } from 'vitest'

import { useAuthStore } from '@/stores/auth'
import { mockedApi } from '@/test/api'
import { authOn } from '@/test/fixtures/auth'
import { httpError, mountView, setAuthState, settle } from '@/test/helpers'
import LoginView from '@/views/LoginView.vue'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

async function mountLogin(path = '/inloggen') {
  return mountView(LoginView, path, () => setAuthState(authOn))
}

async function submitPassword(wrapper: Awaited<ReturnType<typeof mountLogin>>['wrapper'], password: string) {
  await wrapper.get('[data-testid=login-password]').setValue(password)
  await wrapper.get('form').trigger('submit')
  await settle()
}

describe('LoginView', () => {
  it('logs in and goes to the console', async () => {
    api.post.mockResolvedValue({})
    const { wrapper, router } = await mountLogin()
    await submitPassword(wrapper, 'geheim')

    expect(api.post).toHaveBeenCalledWith('/auth/login', { password: 'geheim' })
    expect(useAuthStore().authenticated).toBe(true)
    expect(router.currentRoute.value.name).toBe('console')
    wrapper.unmount()
  })

  it('goes back to the screen in ?redirect= after logging in', async () => {
    api.post.mockResolvedValue({})
    const { wrapper, router } = await mountLogin('/inloggen?redirect=/apparaten/abc')
    await submitPassword(wrapper, 'geheim')
    expect(router.currentRoute.value.fullPath).toBe('/apparaten/abc')
    wrapper.unmount()
  })

  it('ignores a redirect to another site', async () => {
    api.post.mockResolvedValue({})
    const { wrapper, router } = await mountLogin('/inloggen?redirect=//evil.example/x')
    await submitPassword(wrapper, 'geheim')
    expect(router.currentRoute.value.name).toBe('console')
    wrapper.unmount()
  })

  it('says the password is wrong on a 401 and stays on the login screen', async () => {
    api.post.mockRejectedValue(httpError(401, 'Wachtwoord onjuist (backend)'))
    const { wrapper, router } = await mountLogin()
    await submitPassword(wrapper, 'fout')

    expect(wrapper.get('[data-testid=login-error]').text()).toBe('Wachtwoord onjuist')
    expect(useAuthStore().authenticated).toBe(false)
    expect(router.currentRoute.value.name).toBe('login')
    wrapper.unmount()
  })

  it('asks to wait a minute on a 429', async () => {
    api.post.mockRejectedValue(httpError(429, 'detail from the backend'))
    const { wrapper } = await mountLogin()
    await submitPassword(wrapper, 'nogmaals')
    expect(wrapper.get('[data-testid=login-error]').text()).toBe('Te veel pogingen, wacht een minuut')
    wrapper.unmount()
  })

  it('shows the network message when the backend cannot be reached', async () => {
    api.post.mockRejectedValue(new AxiosError('Network Error'))
    const { wrapper } = await mountLogin()
    await submitPassword(wrapper, 'geheim')
    expect(wrapper.get('[data-testid=login-error]').text()).toContain('Geen verbinding')
    wrapper.unmount()
  })

  it('requires a password and focuses the field', async () => {
    const { wrapper } = await mountLogin()
    await submitPassword(wrapper, '')

    expect(api.post).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Vul het wachtwoord in.')
    expect(document.activeElement).toBe(wrapper.get('[data-testid=login-password]').element)
    wrapper.unmount()
  })
})
