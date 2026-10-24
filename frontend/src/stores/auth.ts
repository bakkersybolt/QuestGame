import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api } from '@/services/api'
import type { AuthStatus } from '@/types'

/**
 * Login with the one app password. The session itself is an httpOnly cookie the browser sends along; this
 * store only knows whether the backend accepts it (`GET /auth/me`) and whether login is on at all.
 */
export const useAuthStore = defineStore('auth', () => {
  const authenticated = ref(false)
  /** False when the backend has no `APP_PASSWORD` (development): no login screen, no logout. */
  const authEnabled = ref(true)
  /** True once `/auth/me` answered; until then the guard lets navigation through. */
  const checked = ref(false)
  let pending: Promise<void> | null = null

  function apply(status: AuthStatus): void {
    authenticated.value = status.authenticated
    authEnabled.value = status.auth_enabled
    checked.value = true
  }

  /**
   * Asks the backend once per session (parallel calls share one request). When the backend cannot be reached,
   * `checked` stays false and the next navigation asks again; the screen shows its own API error meanwhile.
   */
  async function check(): Promise<void> {
    if (checked.value) return
    pending ??= api
      .get<AuthStatus>('/auth/me')
      .then((response) => apply(response.data))
      .catch(() => undefined)
      .finally(() => {
        pending = null
      })
    await pending
  }

  /** Rejects with the API error (401 wrong password, 429 too many attempts); the login screen shows it. */
  async function login(password: string): Promise<void> {
    await api.post('/auth/login', { password })
    authenticated.value = true
    checked.value = true
  }

  async function logout(): Promise<void> {
    await api.post('/auth/logout')
    authenticated.value = false
  }

  /** The cookie is no longer accepted (a 401, or the device stream closed with 4401). */
  function markLoggedOut(): void {
    authenticated.value = false
  }

  return { authenticated, authEnabled, checked, check, login, logout, markLoggedOut, apply }
})
