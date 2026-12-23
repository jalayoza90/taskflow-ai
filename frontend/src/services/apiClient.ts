const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'
let accessToken: string | null = null
let accessTokenListener: ((token: string | null) => void) | null = null
let refreshPromise: Promise<boolean> | null = null

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

export function setAccessToken(token: string | null): void {
  accessToken = token
  accessTokenListener?.(token)
}

export function setAccessTokenListener(listener: ((token: string | null) => void) | null): void {
  accessTokenListener = listener
}

function csrfToken(): string | null {
  if (typeof document === 'undefined') return null
  const entry = document.cookie.split('; ').find((cookie) => cookie.startsWith('taskflow_csrf='))
  return entry ? decodeURIComponent(entry.slice('taskflow_csrf='.length)) : null
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown
  authenticated?: boolean
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers(options.headers)
  if (options.body !== undefined) headers.set('Content-Type', 'application/json')
  if (options.authenticated !== false && accessToken) headers.set('Authorization', `Bearer ${accessToken}`)
  if (path === '/auth/refresh' || path === '/auth/logout') {
    const csrf = csrfToken()
    if (csrf) headers.set('X-CSRF-Token', csrf)
  }

  const requestInit: RequestInit = {
    ...options,
    headers,
    credentials: 'include',
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  }

  let response: Response
  try {
    response = await fetch(`${apiBaseUrl}${path}`, requestInit)
  } catch {
    throw new ApiError('Unable to connect to TaskFlow AI. Check your connection and try again.', 0)
  }

  if (response.status === 401 && options.authenticated !== false && path !== '/auth/refresh') {
    const refreshed = await refreshAccessToken()
    if (refreshed && accessToken) {
      headers.set('Authorization', `Bearer ${accessToken}`)
      requestInit.headers = headers
      try {
        response = await fetch(`${apiBaseUrl}${path}`, requestInit)
      } catch {
        throw new ApiError('Unable to connect to TaskFlow AI. Check your connection and try again.', 0)
      }
    }
  }

  if (!response.ok) {
    let message = 'Something went wrong. Please try again.'
    try {
      const payload = (await response.json()) as { detail?: string }
      if (payload.detail) message = payload.detail
    } catch {
      // Keep a safe generic message when the server response is not JSON.
    }
    throw new ApiError(message, response.status)
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

function refreshAccessToken(): Promise<boolean> {
  refreshPromise ??= performRefresh().finally(() => {
    refreshPromise = null
  })
  return refreshPromise
}

async function performRefresh(): Promise<boolean> {
  const csrf = csrfToken()
  if (!csrf) {
    setAccessToken(null)
    return false
  }
  try {
    const response = await fetch(`${apiBaseUrl}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf },
      body: '{}',
    })
    if (!response.ok) {
      setAccessToken(null)
      return false
    }
    const result = (await response.json()) as { access_token: string }
    setAccessToken(result.access_token)
    return true
  } catch {
    setAccessToken(null)
    return false
  }
}
