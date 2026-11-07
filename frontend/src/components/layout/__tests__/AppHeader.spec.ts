import { flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import App from '@/App.vue'
import { useAuthStore } from '@/stores/auth'
import { mockedApi } from '@/test/api'
import { authOff, authOn, playerLoggedIn } from '@/test/fixtures/auth'
import { httpError, mountView, setAuthState, settle } from '@/test/helpers'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

/** Menus render in a portal on <body>, outside the wrapper. */
function inBody(selector: string): HTMLElement | null {
  return document.body.querySelector<HTMLElement>(selector)
}

type Wrapper = Awaited<ReturnType<typeof mountView>>['wrapper']

async function openAdminMenu(wrapper: Wrapper): Promise<void> {
  // reka-ui opens the dropdown on pointerdown or Enter; jsdom has no PointerEvent, so use the keyboard.
  await wrapper.get('[data-testid=nav-admin-menu]').trigger('keydown', { key: 'Enter' })
  await flushPromises()
}

async function openMobileMenu(wrapper: Wrapper): Promise<void> {
  await wrapper.get('[data-testid=nav-mobile-menu]').trigger('click')
  await flushPromises()
}

describe('App navigation', () => {
  beforeEach(() => {
    localStorage.clear()
    document.documentElement.classList.add('dark')
  })

  it('shows the brand and the player screens in the header bar', async () => {
    const { wrapper } = await mountView(App, '/')
    expect(wrapper.get('[data-testid=nav-brand]').text()).toBe('QuestGame')
    const console = wrapper.get('[data-testid=nav-console]')
    expect(console.text()).toBe('Controlescherm')
    expect(console.attributes('aria-current')).toBe('page')
    // Admin screens are not in the bar itself.
    expect(wrapper.find('[data-testid=nav-play-area]').exists()).toBe(false)
    wrapper.unmount()
  })

  it.each(['/', '/kaart', '/c/comm-1'])('has no app header bar for the player on %s', async (path) => {
    const { wrapper } = await mountView(App, path, () => setAuthState(playerLoggedIn))
    expect(wrapper.find('header').exists()).toBe(false)
    wrapper.unmount()
  })

  it('has no app header bar on /start without a session', async () => {
    const { wrapper } = await mountView(App, '/start', () => setAuthState(authOn))
    expect(wrapper.find('header').exists()).toBe(false)
    wrapper.unmount()
  })

  it('has no navigation on the login screen', async () => {
    const { wrapper } = await mountView(App, '/inloggen')
    expect(wrapper.find('header').exists()).toBe(false)
    expect(wrapper.find('[data-testid=nav-admin-menu]').exists()).toBe(false)
    wrapper.unmount()
  })

  it('lists the admin screens, the theme switch and logout in the gear menu', async () => {
    const { wrapper } = await mountView(App, '/')
    await openAdminMenu(wrapper)

    expect(inBody('[data-testid=nav-admin-play-area]')?.textContent?.trim()).toBe('Speelveld')
    expect(inBody('[data-testid=nav-admin-devices]')?.getAttribute('href')).toBe('/apparaten')
    expect(inBody('[data-testid=nav-admin-help]')?.textContent?.trim()).toBe('Help')
    expect(inBody('[data-testid=nav-admin-settings]')?.getAttribute('href')).toBe('/instellingen')
    expect(inBody('[data-testid=nav-theme-toggle]')?.textContent).toContain('Licht thema')
    expect(inBody('[data-testid=nav-logout]')).not.toBeNull()
    wrapper.unmount()
  })

  it('hides logout when login is off', async () => {
    const { wrapper } = await mountView(App, '/', () => setAuthState(authOff))
    await openAdminMenu(wrapper)
    expect(inBody('[data-testid=nav-admin-play-area]')).not.toBeNull()
    expect(inBody('[data-testid=nav-logout]')).toBeNull()
    wrapper.unmount()
  })

  it('switches between the dark and the light theme', async () => {
    const { wrapper } = await mountView(App, '/')
    expect(document.documentElement.classList.contains('dark')).toBe(true)

    await openAdminMenu(wrapper)
    inBody('[data-testid=nav-theme-toggle]')!.click()
    await flushPromises()
    expect(document.documentElement.classList.contains('dark')).toBe(false)

    await openAdminMenu(wrapper)
    expect(inBody('[data-testid=nav-theme-toggle]')?.textContent).toContain('Donker thema')
    inBody('[data-testid=nav-theme-toggle]')!.click()
    await flushPromises()
    expect(document.documentElement.classList.contains('dark')).toBe(true)
    wrapper.unmount()
  })

  it('logs out and goes to the login screen', async () => {
    api.post.mockResolvedValue({})
    const { wrapper, router } = await mountView(App, '/apparaten')
    await openAdminMenu(wrapper)
    inBody('[data-testid=nav-logout]')!.click()
    await settle()

    expect(api.post).toHaveBeenCalledWith('/auth/logout')
    expect(useAuthStore().authenticated).toBe(false)
    expect(router.currentRoute.value.name).toBe('login')
    wrapper.unmount()
  })

  it('stays put when logging out fails', async () => {
    api.post.mockRejectedValue(httpError(500))
    const { wrapper, router } = await mountView(App, '/apparaten')
    await openAdminMenu(wrapper)
    inBody('[data-testid=nav-logout]')!.click()
    await settle()
    expect(router.currentRoute.value.name).toBe('devices')
    wrapper.unmount()
  })

  it('has everything in the phone menu', async () => {
    const { wrapper } = await mountView(App, '/')
    await openMobileMenu(wrapper)

    expect(inBody('[data-testid=nav-mobile-console]')?.textContent?.trim()).toBe('Controlescherm')
    expect(inBody('[data-testid=nav-mobile-play-area]')?.getAttribute('href')).toBe('/speelveld')
    expect(inBody('[data-testid=nav-mobile-devices]')).not.toBeNull()
    expect(inBody('[data-testid=nav-mobile-help]')).not.toBeNull()
    expect(inBody('[data-testid=nav-theme-toggle]')?.textContent).toContain('Licht thema')
    expect(inBody('[data-testid=nav-logout]')).not.toBeNull()
    wrapper.unmount()
  })

  it('hides logout in the phone menu when login is off', async () => {
    const { wrapper } = await mountView(App, '/', () => setAuthState(authOff))
    await openMobileMenu(wrapper)
    expect(inBody('[data-testid=nav-mobile-play-area]')).not.toBeNull()
    expect(inBody('[data-testid=nav-logout]')).toBeNull()
    wrapper.unmount()
  })
})
