export function AuthFeedback({ message, kind = 'error' }: { message: string; kind?: 'error' | 'success' }) {
  return (
    <p
      role={kind === 'error' ? 'alert' : 'status'}
      className={`rounded-lg px-3.5 py-3 text-sm ${kind === 'error' ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-800'}`}
    >
      {message}
    </p>
  )
}
