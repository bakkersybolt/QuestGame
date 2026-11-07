/** Login as admin (the app password) or as player (the code of a communicator): `/api/v1/auth`. */
import type { components } from './schema'

/** `auth_enabled` false: no password set (development); without a cookie you are then the admin. */
export type AuthStatus = components['schemas']['AuthStatus']
/** `admin` (password, or login off) or `player` (code of a communicator). */
export type Role = components['schemas']['Role']
export type PlayerLoginRequest = components['schemas']['PlayerLoginRequest']
