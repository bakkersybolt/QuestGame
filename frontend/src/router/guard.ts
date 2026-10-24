import type { NavigationGuardWithThis, Router } from 'vue-router'

import { useAuthStore } from '@/stores/auth'

/**
 * Login guard: waits for `auth.check()`. A screen that is not `meta.public` needs a login when login is on;
 * the login screen itself is skipped when login is off. Until `/auth/me` answered (backend unreachable)
 * navigation goes through; the backend still refuses every call without the cookie.
 */
export const authGuard: NavigationGuardWithThis<undefined> = async (to) => {
  const auth = useAuthStore()
  await auth.check()
  if (!auth.checked) return true
  if (to.name === 'login') return auth.authEnabled ? true : { name: 'home' }
  if (to.meta.public || !auth.authEnabled || auth.authenticated) return true
  return { name: 'login', query: { redirect: to.fullPath } }
}

/** After a 401 (or 4401 on the device stream): logged out, to the login screen, and back here afterwards. */
export function goToLogin(router: Router): void {
  useAuthStore().markLoggedOut()
  const current = router.currentRoute.value
  if (current.name === 'login') return
  void router.push({ name: 'login', query: { redirect: current.fullPath } })
}
