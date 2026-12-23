import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { useDispatch } from 'react-redux'
import { Link, useLocation } from 'react-router-dom'
import type { AppDispatch } from '../../app/store'
import { setAccessToken } from '../../services/apiClient'
import { authApi } from '../../services/authApi'
import { sessionEnded } from './authSlice'
import { AuthFeedback } from './AuthFeedback'
import { AuthShell } from './AuthShell'
import { PasswordField } from './PasswordField'

export function ResetPasswordPage() {
  const location = useLocation()
  const token = new URLSearchParams(location.hash.slice(1)).get('token') ?? ''
  const [validationMessage, setValidationMessage] = useState<string | null>(null)
  const dispatch = useDispatch<AppDispatch>()
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: (password: string) => authApi.resetPassword(token, password),
    onSuccess: () => {
      setAccessToken(null)
      dispatch(sessionEnded())
      queryClient.clear()
    },
  })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setValidationMessage(null)
    const form = new FormData(event.currentTarget)
    const password = String(form.get('password'))
    if (password.length < 12) {
      setValidationMessage('Choose a password with at least 12 characters.')
      return
    }
    if (password !== String(form.get('confirm-password'))) {
      setValidationMessage('The passwords do not match.')
      return
    }
    mutation.mutate(password)
  }

  return (
    <AuthShell title="Choose a new password" subtitle="Reset links are one-time use and expire after 30 minutes.">
      {!token && <AuthFeedback message="This reset link is missing its token. Request a new link to continue." />}
      {mutation.data ? (
        <AuthFeedback kind="success" message={mutation.data.message} />
      ) : token ? (
        <form className="space-y-5" onSubmit={submit} noValidate>
          {validationMessage && <AuthFeedback message={validationMessage} />}
          {mutation.error && <AuthFeedback message={mutation.error.message} />}
          <PasswordField id="password" name="password" label="New password" minLength={12} autoComplete="new-password" />
          <PasswordField id="confirm-password" name="confirm-password" label="Confirm new password" minLength={12} autoComplete="new-password" />
          <button disabled={mutation.isPending} className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60">
            {mutation.isPending ? 'Updating password…' : 'Reset password'}
          </button>
        </form>
      ) : null}
      <p className="mt-6 text-center text-sm"><Link to="/login" className="font-semibold text-indigo-700">Return to sign in</Link></p>
    </AuthShell>
  )
}
