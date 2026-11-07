/** Answers of `GET /auth/me` (`AuthStatus`) per login state. */
import type { AuthStatus } from '@/types'

/** Login is on, no (valid) session cookie: the guard sends to /inloggen (admin screen) or /start (player). */
export const authOn: AuthStatus = { authenticated: false, auth_enabled: true, role: null }

/** No `APP_PASSWORD` (development), no player cookie: you are the admin, no login screen and no logout. */
export const authOff: AuthStatus = { authenticated: true, auth_enabled: false, role: 'admin' }

/** Login is on and the session cookie of the admin is valid. */
export const loggedIn: AuthStatus = { authenticated: true, auth_enabled: true, role: 'admin' }

/** Logged in as the player with the code of the communicator (#10). */
export const playerLoggedIn: AuthStatus = { authenticated: true, auth_enabled: true, role: 'player' }

/** Login off, but logged in as the player with the code: the player (logging out makes you the admin). */
export const playerLoginOff: AuthStatus = { authenticated: true, auth_enabled: false, role: 'player' }
