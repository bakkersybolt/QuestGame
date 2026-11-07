import type { NavigationGuardWithThis, RouteLocationNormalized, Router } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

/**
 * Login and role guard: waits for `auth.check()`.
 * - A player may only open `meta.player` screens (#10, #2, #11, `/start`); anything else goes to `/`.
 * - Without a session (login on): player screens go to `/start`, admin screens to `/inloggen`; `meta.public`
 *   screens are open to everyone. The login screen itself is skipped when login is off.
 * Until `/auth/me` answered (backend unreachable) navigation goes through; the backend still refuses every call
 * without the cookie.
 */
export const authGuard: NavigationGuardWithThis<undefined> = async (to) => {
  const auth = useAuthStore()
  await auth.check()
  if (!auth.checked) return true
  if (auth.role === 'player') return to.meta.player ? true : { name: 'console' }
  if (to.name === 'login') return auth.authEnabled ? true : { name: 'console' }
  if (to.meta.public || !auth.authEnabled || auth.authenticated) return true
  return loginRoute(to)
}

/** Where someone without a session goes: `/start` from a player screen, else `/inloggen` (and back after). */
function loginRoute(route: RouteLocationNormalized) {
  if (route.meta.player) return { name: 'player-start' }
  return { name: 'login', query: { redirect: route.fullPath } }
}

/**
 * After a 401 (or 4401 on a stream): logged out, to `/start` (player screen) or the login screen, and back
 * here after logging in as admin.
 */
export function goToLogin(router: Router): void {
  useAuthStore().markLoggedOut()
  const current = router.currentRoute.value
  if (current.name === 'login' || current.name === 'player-start') return
  void router.push(loginRoute(current))
}
