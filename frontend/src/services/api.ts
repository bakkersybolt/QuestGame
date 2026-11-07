import axios from 'axios'

export const api = axios.create({
  // Relative: in development the Vite proxy forwards /api to the backend (see vite.config.ts).
  // Set VITE_API_URL only when the API lives on another origin.
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
  // The session is an httpOnly cookie (same origin); also send it when VITE_API_URL is another origin
  withCredentials: true,
})

/**
 * What happens when the backend no longer accepts the session cookie. Registered by `src/router/index.ts`
 * (store + router), so this module does not import the router (that would be an import cycle).
 */
let unauthorizedHandler: (() => void) | null = null

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler
}

/** Report an expired or missing session, e.g. from the device stream (close code 4401). */
export function notifyUnauthorized(): void {
  unauthorizedHandler?.()
}

/**
 * A 401 on a login itself means "wrong password" or "wrong code": the login screen (#1) or #10 shows that,
 * nothing else happens.
 */
function isLoginRequest(url: string | undefined): boolean {
  const path = (url ?? '').replace(/\/+$/, '')
  return path.endsWith('/auth/login') || path.endsWith('/auth/player-login')
}

api.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error) && error.response?.status === 401 && !isLoginRequest(error.config?.url)) {
      notifyUnauthorized()
    }
    return Promise.reject(error)
  },
)

export default api
