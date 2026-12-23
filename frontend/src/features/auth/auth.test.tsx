import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { Provider } from 'react-redux'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { configureStore } from '@reduxjs/toolkit'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import authReducer, { sessionEnded, sessionStarted } from './authSlice'
import { LoginPage } from './LoginPage'
import { RegisterPage } from './RegisterPage'
import { ProtectedRoute } from './ProtectedRoute'
import { AppLayout } from '../../components/layout/AppLayout'
import { authApi } from '../../services/authApi'
import { setAccessToken } from '../../services/apiClient'

vi.mock('../../services/authApi', () => ({
  authApi: {
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    me: vi.fn(),
    refresh: vi.fn(),
  },
}))

function renderWithProviders(ui: ReactNode, initialToken: string | null = null, initialPath = '/') {
  const store = configureStore({
    reducer: { auth: authReducer },
    preloadedState: { auth: { accessToken: initialToken, initialized: true } },
  })
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } })
  return {
    store,
    ...render(
      <Provider store={store}>
        <QueryClientProvider client={queryClient}>
          <MemoryRouter initialEntries={[initialPath]}>{ui}</MemoryRouter>
        </QueryClientProvider>
      </Provider>,
    ),
  }
}

describe('authentication UI', () => {
  afterEach(() => cleanup())

  beforeEach(() => {
    vi.mocked(authApi.me).mockResolvedValue({
      id: 'user-1', email: 'member@example.com', created_at: new Date().toISOString(), organizations: [],
    })
    vi.mocked(authApi.logout).mockResolvedValue(undefined)
  })

  it('shows login validation without calling the API', async () => {
    renderWithProviders(<LoginPage />)
    fireEvent.submit(screen.getByRole('button', { name: 'Sign in' }).closest('form')!)

    expect(await screen.findByRole('alert')).toHaveTextContent('Enter your email and password.')
    expect(authApi.login).not.toHaveBeenCalled()
  })

  it('validates registration passwords before making a request', async () => {
    renderWithProviders(<RegisterPage />)
    fireEvent.change(screen.getByLabelText('Organization name'), { target: { value: 'Studio' } })
    fireEvent.change(screen.getByLabelText('Work email'), { target: { value: 'owner@example.com' } })
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'long-enough-password' } })
    fireEvent.change(screen.getByLabelText('Confirm password'), { target: { value: 'different-password' } })
    fireEvent.submit(screen.getByRole('button', { name: 'Create account' }).closest('form')!)

    expect(await screen.findByRole('alert')).toHaveTextContent('The passwords do not match.')
    expect(authApi.register).not.toHaveBeenCalled()
  })

  it('redirects protected content to sign in when no access token exists', async () => {
    renderWithProviders(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route element={<ProtectedRoute />}><Route path="/private" element={<p>Private workspace</p>} /></Route>
      </Routes>,
      null,
      '/private',
    )

    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()
  })

  it('clears in-memory authentication on logout', async () => {
    setAccessToken('access-token')
    const { store } = renderWithProviders(
      <Routes><Route element={<AppLayout />}><Route path="/" element={<p>Workspace content</p>} /></Route></Routes>,
      'access-token',
    )

    fireEvent.click(screen.getByRole('button', { name: 'Sign out' }))
    await waitFor(() => expect(store.getState().auth.accessToken).toBeNull())
    expect(store.getState().auth.initialized).toBe(true)
    expect(authApi.logout).toHaveBeenCalledOnce()
    setAccessToken(null)
  })

  it('auth state is held in the Redux store and cleared by logout action', () => {
    const store = configureStore({ reducer: { auth: authReducer } })
    store.dispatch(sessionStarted('memory-token'))
    expect(store.getState().auth.accessToken).toBe('memory-token')
    store.dispatch(sessionEnded())
    expect(store.getState().auth.accessToken).toBeNull()
  })
})
