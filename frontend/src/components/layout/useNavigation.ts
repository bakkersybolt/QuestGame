import { computed } from 'vue'
import { useRoute, useRouter, type RouteRecordRaw } from 'vue-router'

import { useApiError } from '@/composables/useApiError'
import { routes } from '@/router/routes'
import { useAuthStore } from '@/stores/auth'

/** A link in the navigation: a route with `meta.nav`, grouped by `meta.navGroup`. */
export interface NavLink {
  name: string
  label: string
  path: string
}

function linksOf(group: 'player' | 'admin'): NavLink[] {
  return routes
    .filter((route: RouteRecordRaw) => route.meta?.nav && route.meta.navGroup === group)
    .map((route) => ({ name: String(route.name), label: route.meta?.nav ?? '', path: route.path }))
}

/** The player screens in the header bar ("Controlescherm"). */
export const playerLinks: NavLink[] = linksOf('player')
/** The admin screens in the gear menu "Beheer" (Speelveld, Help, Apparaten, Instellingen). */
export const adminLinks: NavLink[] = linksOf('admin')

/** Shared by the header bar, the gear menu and the phone menu. */
export function useNavigation() {
  const route = useRoute()
  const router = useRouter()
  const auth = useAuthStore()
  const { showError } = useApiError()

  /** Active on the screen itself and on the screens below it (`/apparaten` and `/apparaten/:id`). */
  function isActive(link: NavLink): boolean {
    if (link.path === '/') return route.path === '/'
    return route.path === link.path || route.path.startsWith(`${link.path}/`)
  }

  /** "Uitloggen" only makes sense when login is on (`APP_PASSWORD` set on the backend). */
  const canLogout = computed(() => auth.authEnabled)

  async function logout(): Promise<void> {
    try {
      await auth.logout()
      await router.push({ name: 'login' })
    } catch (error) {
      showError(error, 'Uitloggen is niet gelukt.')
    }
  }

  return { isActive, canLogout, logout }
}
