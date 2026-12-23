import { NavLink, Outlet } from 'react-router-dom'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useDispatch } from 'react-redux'
import type { AppDispatch } from '../../app/store'
import { authApi } from '../../services/authApi'
import { ApiError, setAccessToken } from '../../services/apiClient'
import { sessionEnded } from '../../features/auth/authSlice'
import { useCurrentUser } from '../../features/auth/useCurrentUser'

const navigation = [
  { label: 'Overview', to: '/' },
  { label: 'Projects', to: '/projects' },
  { label: 'Tasks', to: '/tasks' },
]

export function AppLayout() {
  const [logoutError, setLogoutError] = useState<string | null>(null)
  const currentUser = useCurrentUser()
  const dispatch = useDispatch<AppDispatch>()
  const queryClient = useQueryClient()
  const logoutMutation = useMutation({
    mutationFn: authApi.logout,
    onSuccess: () => {
      setAccessToken(null)
      dispatch(sessionEnded())
      queryClient.clear()
    },
    onError: (error: Error) => {
      if (error instanceof ApiError && error.status === 401) {
        setAccessToken(null)
        dispatch(sessionEnded())
        queryClient.clear()
      } else {
        setLogoutError('Could not sign out. Check your connection and try again.')
      }
    },
  })
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 md:flex">
      <aside className="border-b border-slate-200 bg-white p-5 md:min-h-screen md:w-60 md:border-b-0 md:border-r">
        <div className="flex items-center justify-between gap-3 md:block">
          <NavLink className="text-lg font-semibold tracking-tight" to="/">TaskFlow AI</NavLink>
          <div className="text-right md:mt-6 md:text-left">
            <p className="max-w-44 truncate text-xs text-slate-500" aria-label="Current user email">
              {currentUser.data?.email ?? (currentUser.isPending ? 'Loading profile…' : '')}
            </p>
            <button
              type="button"
              disabled={logoutMutation.isPending}
              onClick={() => logoutMutation.mutate()}
              className="mt-1 text-xs font-semibold text-indigo-700 hover:text-indigo-900 disabled:opacity-50"
            >
              {logoutMutation.isPending ? 'Signing out…' : 'Sign out'}
            </button>
            {logoutError && <p role="alert" className="mt-1 max-w-44 text-xs text-rose-700">{logoutError}</p>}
          </div>
        </div>
        <nav aria-label="Main navigation" className="mt-6 flex gap-2 md:flex-col">
          {navigation.map(({ label, to }) => (
            <NavLink
              key={to}
              end={to === '/'}
              to={to}
              className={({ isActive }) =>
                `rounded-md px-3 py-2 text-sm ${isActive ? 'bg-indigo-50 font-medium text-indigo-700' : 'text-slate-600 hover:bg-slate-100'}`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="w-full p-6 md:p-10">
        <div className="mx-auto max-w-5xl">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
