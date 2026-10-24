/** Answers of `GET /auth/me` (`AuthStatus`) per login state. */
import type { AuthStatus } from '@/types'

/** Login is on, no (valid) session cookie: the guard sends to /inloggen. */
export const authOn: AuthStatus = { authenticated: false, auth_enabled: true }

/** No `APP_PASSWORD` (development): everything is open, no login screen and no logout. */
export const authOff: AuthStatus = { authenticated: true, auth_enabled: false }

/** Login is on and the session cookie is valid. */
export const loggedIn: AuthStatus = { authenticated: true, auth_enabled: true }
