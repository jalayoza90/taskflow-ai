import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useDispatch } from 'react-redux'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import type { AppDispatch } from '../../app/store'
import { sessionStarted } from './authSlice'
import { useAccessToken } from './authHooks'
import { AuthFeedback } from './AuthFeedback'
import { AuthShell } from './AuthShell'
import { PasswordField } from './PasswordField'
import { authApi } from '../../services/authApi'
import { setAccessToken } from '../../services/apiClient'

export function LoginPage() {
  const token = useAccessToken()
  const dispatch = useDispatch<AppDispatch>()
  const navigate = useNavigate()
  const location = useLocation()
  const [validationMessage, setValidationMessage] = useState<string | null>(null)
  const mutation = useMutation({
    mutationFn: authApi.login,
    onSuccess: (result) => {
      setAccessToken(result.access_token)
      dispatch(sessionStarted(result.access_token))
      const destination = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ?? '/'
      navigate(destination, { replace: true })
    },
  })
  if (token) return <Navigate to="/" replace />

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setValidationMessage(null)
    const form = new FormData(event.currentTarget)
    const email = String(form.get('email')).trim()
    const password = String(form.get('password'))
    if (!email || !password) {
      setValidationMessage('Enter your email and password.')
      return
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setValidationMessage('Enter a valid email address.')
      return
    }
    mutation.mutate({ email, password })
  }

  return (
    <AuthShell title="Welcome back" subtitle="Sign in to continue to your workspace.">
      <form className="space-y-5" onSubmit={submit} noValidate>
        {validationMessage && <AuthFeedback message={validationMessage} />}
        {mutation.error && <AuthFeedback message={mutation.error.message} />}
        <div>
          <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-slate-700">Work email</label>
          <input id="email" name="email" type="email" autoComplete="email" required className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100" />
        </div>
        <PasswordField id="password" name="password" label="Password" autoComplete="current-password" />
        <div className="flex justify-end">
          <Link to="/forgot-password" className="text-sm font-medium text-indigo-700 hover:text-indigo-800">Forgot password?</Link>
        </div>
        <button disabled={mutation.isPending} className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-indigo-700 disabled:cursor-wait disabled:opacity-60">
          {mutation.isPending ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-600">
        New to TaskFlow AI? <Link to="/register" className="font-semibold text-indigo-700">Create an account</Link>
      </p>
    </AuthShell>
  )
}
