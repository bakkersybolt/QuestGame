import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { defineComponent, h } from 'vue'

import { authGuard, goToLogin } from '@/router/guard'
import { routes } from '@/router/routes'
import { useAuthStore } from '@/stores/auth'
import { mockedApi } from '@/test/api'
import { authOff, authOn, loggedIn, playerLoggedIn, playerLoginOff } from '@/test/fixtures/auth'
import { httpError } from '@/test/helpers'
import type { AuthStatus } from '@/types'

vi.mock('@/services/api', () => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}))
const api = mockedApi()

const Stub = defineComponent({ render: () => h('div') })

function makeRouter() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: routes.map((r) => ({ ...r, component: Stub }) as typeof r),
  })
  router.beforeEach(authGuard)
  return router
}

async function visit(path: string, status: AuthStatus) {
  api.get.mockResolvedValue({ data: status })
  const router = makeRouter()
  await router.push(path)
  return router.currentRoute.value
}

describe('auth guard', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('sends to the login screen with a redirect when not logged in', async () => {
    const route = await visit('/speelveld?x=1', authOn)
    expect(route.name).toBe('login')
    expect(route.query.redirect).toBe('/speelveld?x=1')
  })

  it('lets a logged-in user through', async () => {
    expect((await visit('/speelveld', loggedIn)).name).toBe('play-area')
  })

  it('lets everyone through when login is off', async () => {
    expect((await visit('/apparaten', authOff)).name).toBe('devices')
  })

  it('shows the login screen when login is on', async () => {
    expect((await visit('/inloggen', authOn)).name).toBe('login')
  })

  it('skips the login screen when login is off', async () => {
    expect((await visit('/inloggen', authOff)).name).toBe('console')
  })

  it.each([
    ['/', 'console'],
    ['/kaart', 'player-map'],
    ['/c/comm-1', 'player-connect'],
    ['/start', 'player-start'],
  ])('lets the player open the player screen %s', async (path, name) => {
    expect((await visit(path, playerLoggedIn)).name).toBe(name)
  })

  it.each(['/apparaten', '/speelveld', '/instellingen', '/help', '/inloggen'])(
    'sends the player from %s to the console',
    async (path) => {
      expect((await visit(path, playerLoggedIn)).name).toBe('console')
    },
  )

  it('keeps a player cookie a player also when login is off', async () => {
    expect((await visit('/apparaten', playerLoginOff)).name).toBe('console')
  })

  it.each(['/', '/kaart'])('sends %s without a session to /start', async (path) => {
    const route = await visit(path, authOn)
    expect(route.name).toBe('player-start')
  })

  it.each(['/c/comm-1', '/start'])('opens %s without a session', async (path) => {
    expect((await visit(path, authOn)).meta.public).toBe(true)
  })

  it('lets the admin open the player screens', async () => {
    expect((await visit('/kaart', loggedIn)).name).toBe('player-map')
    expect((await visit('/', authOff)).name).toBe('console')
  })

  it('lets navigation through while /auth/me cannot be reached', async () => {
    api.get.mockRejectedValue(httpError(502))
    const router = makeRouter()
    await router.push('/apparaten')
    expect(router.currentRoute.value.name).toBe('devices')
  })

  it('goToLogin logs out and remembers where the user was', async () => {
    const router = makeRouter()
    api.get.mockResolvedValue({ data: loggedIn })
    await router.push('/apparaten/kas')
    goToLogin(router)
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('login'))
    expect(router.currentRoute.value.query.redirect).toBe('/apparaten/kas')
    expect(useAuthStore().authenticated).toBe(false)
  })

  it('goToLogin sends from a player screen to /start', async () => {
    const router = makeRouter()
    api.get.mockResolvedValue({ data: playerLoggedIn })
    await router.push('/kaart')
    goToLogin(router)
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('player-start'))
    expect(useAuthStore().role).toBeNull()
  })
})
