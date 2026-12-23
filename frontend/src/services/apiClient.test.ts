import { afterEach, describe, expect, it, vi } from 'vitest'
import { apiRequest, setAccessToken, setAccessTokenListener } from './apiClient'

function jsonResponse(status: number, payload: unknown): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => payload,
  } as Response
}

describe('API client token refresh', () => {
  afterEach(() => {
    vi.unstubAllGlobals()
    setAccessTokenListener(null)
    setAccessToken(null)
    document.cookie = 'taskflow_csrf=; Max-Age=0; path=/'
  })

  it('refreshes once for parallel expired-token requests and retries them', async () => {
    document.cookie = 'taskflow_csrf=csrf-value; path=/'
    setAccessToken('expired-access-token')
    const listener = vi.fn()
    setAccessTokenListener(listener)
    const refresh = vi.fn(async () => jsonResponse(200, { access_token: 'fresh-access-token' }))
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
      if (String(_input).endsWith('/auth/refresh')) return refresh()
      const authorization = new Headers(init?.headers).get('Authorization')
      return authorization === 'Bearer fresh-access-token'
        ? jsonResponse(200, { ok: true })
        : jsonResponse(401, { detail: 'expired' })
    })
    vi.stubGlobal('fetch', fetchMock)

    const results = await Promise.all([
      apiRequest<{ ok: boolean }>('/auth/me'),
      apiRequest<{ ok: boolean }>('/auth/me'),
    ])

    expect(results).toEqual([{ ok: true }, { ok: true }])
    expect(refresh).toHaveBeenCalledOnce()
    expect(listener).toHaveBeenCalledWith('fresh-access-token')
  })
})
