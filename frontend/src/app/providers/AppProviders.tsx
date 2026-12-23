import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Provider as ReduxProvider } from 'react-redux'
import { RouterProvider } from 'react-router-dom'
import { store } from '../store'
import { router } from '../../routes/router'
import { authApi } from '../../services/authApi'
import { setAccessToken, setAccessTokenListener } from '../../services/apiClient'
import { sessionEnded, sessionStarted } from '../../features/auth/authSlice'
import type { AuthResponse } from '../../types/auth'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, refetchOnWindowFocus: false },
  },
})

let restoreRequest: Promise<AuthResponse | null> | null = null

function restoreSession(): Promise<AuthResponse | null> {
  restoreRequest ??= authApi.refresh().catch(() => null)
  return restoreRequest
}

export function AppProviders() {
  const [ready, setReady] = useState(false)

  useEffect(() => {
    let active = true
    setAccessTokenListener((token) => {
      if (!active) return
      store.dispatch(token ? sessionStarted(token) : sessionEnded())
    })
    void restoreSession().then((result) => {
      if (!active) return
      if (result) {
        setAccessToken(result.access_token)
      } else {
        setAccessToken(null)
      }
      setReady(true)
    })
    return () => {
      active = false
      setAccessTokenListener(null)
    }
  }, [])

  return (
    <ReduxProvider store={store}>
      <QueryClientProvider client={queryClient}>
        {ready ? <RouterProvider router={router} /> : <div className="grid min-h-screen place-items-center text-sm text-slate-600">Loading your workspace…</div>}
      </QueryClientProvider>
    </ReduxProvider>
  )
}
