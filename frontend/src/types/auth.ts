/** Login with the one app password (`/api/v1/auth`, `backend/app/schemas/auth.py`). */
import type { components } from './schema'

/** `auth_enabled` false: no password set (development), everything is open. */
export type AuthStatus = components['schemas']['AuthStatus']
