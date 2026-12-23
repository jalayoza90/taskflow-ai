import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { authApi } from '../../services/authApi'
import { AuthFeedback } from './AuthFeedback'
import { AuthShell } from './AuthShell'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const mutation = useMutation({ mutationFn: authApi.forgotPassword })

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    mutation.mutate(email.trim())
  }

  return (
    <AuthShell title="Reset your password" subtitle="We’ll start a reset request for your account.">
      {mutation.data ? (
        <AuthFeedback kind="success" message={`${mutation.data.message} In local development, check Mailpit at localhost:8025.`} />
      ) : (
        <form className="space-y-5" onSubmit={submit}>
          {mutation.error && <AuthFeedback message={mutation.error.message} />}
          <div>
            <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-slate-700">Work email</label>
            <input id="email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100" />
          </div>
          <button disabled={mutation.isPending} className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60">
            {mutation.isPending ? 'Requesting…' : 'Send reset instructions'}
          </button>
        </form>
      )}
      <p className="mt-6 text-center text-sm"><Link to="/login" className="font-semibold text-indigo-700">Return to sign in</Link></p>
    </AuthShell>
  )
}
