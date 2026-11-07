import { afterEach, describe, expect, it, vi } from 'vitest'
import { AxiosError, AxiosHeaders, type InternalAxiosRequestConfig } from 'axios'

import { api, setUnauthorizedHandler } from '@/services/api'

/** Let every request fail with `status`, as the backend would answer. */
function answerWith(status: number) {
  api.defaults.adapter = (config: InternalAxiosRequestConfig) =>
    Promise.reject(
      new AxiosError('Request failed', 'ERR_BAD_REQUEST', config, null, {
        status,
        statusText: '',
        headers: new AxiosHeaders(),
        config,
        data: { detail: 'x' },
      }),
    )
}

describe('api 401 handling', () => {
  afterEach(() => setUnauthorizedHandler(null))

  it('sends the cookie along', () => {
    expect(api.defaults.withCredentials).toBe(true)
  })

  it('reports a 401 and still rejects', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    answerWith(401)
    await expect(api.get('/play-area')).rejects.toMatchObject({ response: { status: 401 } })
    expect(handler).toHaveBeenCalledTimes(1)
  })

  it('leaves a 401 of the login itself to the login screen', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    answerWith(401)
    await expect(api.post('/auth/login', { password: 'fout' })).rejects.toBeInstanceOf(AxiosError)
    expect(handler).not.toHaveBeenCalled()
  })

  it('leaves a 401 of the player login (wrong code) to #10', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    answerWith(401)
    const body = { device_id: 'comm-1', code: '0000' }
    await expect(api.post('/auth/player-login', body)).rejects.toBeInstanceOf(AxiosError)
    expect(handler).not.toHaveBeenCalled()
  })

  it('does not react to other errors', async () => {
    const handler = vi.fn()
    setUnauthorizedHandler(handler)
    answerWith(500)
    await expect(api.get('/devices')).rejects.toBeInstanceOf(AxiosError)
    expect(handler).not.toHaveBeenCalled()
  })

  it('sends no Authorization header any more (no JWT)', async () => {
    let headers: InternalAxiosRequestConfig['headers'] | undefined
    localStorage.setItem('access_token', 'oud')
    api.defaults.adapter = async (config: InternalAxiosRequestConfig) => {
      headers = config.headers
      return { data: {}, status: 200, statusText: 'OK', headers: {}, config }
    }
    await api.get('/health')
    expect(headers?.Authorization).toBeUndefined()
    localStorage.removeItem('access_token')
  })
})
