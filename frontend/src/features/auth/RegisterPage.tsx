import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useDispatch } from 'react-redux'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import type { AppDispatch } from '../../app/store'
import { setAccessToken } from '../../services/apiClient'
import { authApi } from '../../services/authApi'
import { AuthFeedback } from './AuthFeedback'
import { AuthShell } from './AuthShell'
import { authSliceActions, useAccessToken } from './authHooks'
import { PasswordField } from './PasswordField'

export function RegisterPage() {
  const token = useAccessToken()
  const dispatch = useDispatch<AppDispatch>()
  const navigate = useNavigate()
  const [validationMessage, setValidationMessage] = useState<string | null>(null)
  const mutation = useMutation({
    mutationFn: authApi.register,
    onSuccess: (result) => {
      setAccessToken(result.access_token)
      dispatch(authSliceActions.sessionStarted(result.access_token))
      navigate('/', { replace: true })
    },
  })
  if (token) return <Navigate to="/" replace />

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setValidationMessage(null)
    const form = new FormData(event.currentTarget)
    const password = String(form.get('password'))
    const confirmation = String(form.get('confirm-password'))
    const email = String(form.get('email')).trim()
    const organizationName = String(form.get('organization-name')).trim()
    if (organizationName.length < 2 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setValidationMessage('Enter a valid organization name and email address.')
      return
    }
    if (password.length < 12) {
      setValidationMessage('Choose a password with at least 12 characters.')
      return
    }
    if (password !== confirmation) {
      setValidationMessage('The passwords do not match.')
      return
    }
    mutation.mutate({
      email,
      password,
      organization_name: organizationName,
    })
  }

  return (
    <AuthShell title="Create your workspace" subtitle="Start with a secure account and your first organization.">
      <form className="space-y-4" onSubmit={submit} noValidate>
        {validationMessage && <AuthFeedback message={validationMessage} />}
        {mutation.error && <AuthFeedback message={mutation.error.message} />}
        <div>
          <label htmlFor="organization-name" className="mb-1.5 block text-sm font-medium text-slate-700">Organization name</label>
          <input id="organization-name" name="organization-name" required minLength={2} maxLength={160} autoComplete="organization" className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100" />
        </div>
        <div>
          <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-slate-700">Work email</label>
          <input id="email" name="email" type="email" autoComplete="email" required className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100" />
        </div>
        <PasswordField id="password" name="password" label="Password" minLength={12} autoComplete="new-password" />
        <PasswordField id="confirm-password" name="confirm-password" label="Confirm password" minLength={12} autoComplete="new-password" />
        <button disabled={mutation.isPending} className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-wait disabled:opacity-60">
          {mutation.isPending ? 'Creating workspace…' : 'Create account'}
        </button>
      </form>
      <p className="mt-6 text-center text-sm text-slate-600">
        Already have an account? <Link to="/login" className="font-semibold text-indigo-700">Sign in</Link>
      </p>
    </AuthShell>
  )
}
