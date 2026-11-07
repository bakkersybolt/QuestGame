import { defineStore } from 'pinia'
import { ref } from 'vue'

import { api } from '@/services/api'
import type { AuthStatus, PlayerLoginRequest, Role } from '@/types'

/**
 * Login as admin (the app password) or as player (the code of a communicator). The session itself is an
 * httpOnly cookie the browser sends along; this store only knows whether the backend accepts it
 * (`GET /auth/me`), with which role, and whether login is on at all.
 */
export const useAuthStore = defineStore('auth', () => {
  const authenticated = ref(false)
  /** `admin` or `player`; null when not logged in. With login off and no player cookie: `admin`. */
  const role = ref<Role | null>(null)
  /** False when the backend has no `APP_PASSWORD` (development): no login screen, no logout. */
  const authEnabled = ref(true)
  /** True once `/auth/me` answered; until then the guard lets navigation through. */
  const checked = ref(false)
  let pending: Promise<void> | null = null

  function apply(status: AuthStatus): void {
    authenticated.value = status.authenticated
    authEnabled.value = status.auth_enabled
    role.value = status.role ?? null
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
    role.value = 'admin'
    checked.value = true
  }

  /**
   * Logs in as the player with the code of the communicator (#10). Rejects with the API error (404 unknown
   * communicator, 401 wrong code, 429 too many attempts); the screen shows it (error code table, sprint 5).
   */
  async function playerLogin(deviceId: string, code: string): Promise<void> {
    const body: PlayerLoginRequest = { device_id: deviceId, code }
    await api.post('/auth/player-login', body)
    authenticated.value = true
    role.value = 'player'
    checked.value = true
  }

  /** Clears the cookie. With login off you are the admin again afterwards. */
  async function logout(): Promise<void> {
    await api.post('/auth/logout')
    authenticated.value = !authEnabled.value
    role.value = authEnabled.value ? null : 'admin'
  }

  /** The cookie is no longer accepted (a 401, or a stream closed with 4401). */
  function markLoggedOut(): void {
    authenticated.value = false
    role.value = null
  }

  return {
    authenticated,
    role,
    authEnabled,
    checked,
    check,
    login,
    playerLogin,
    logout,
    markLoggedOut,
    apply,
  }
})
