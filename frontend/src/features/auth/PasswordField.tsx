import { useState } from 'react'

interface PasswordFieldProps {
  id: string
  label: string
  name: string
  minLength?: number
  autoComplete: string
}

export function PasswordField({ id, label, name, minLength, autoComplete }: PasswordFieldProps) {
  const [visible, setVisible] = useState(false)
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-slate-700">{label}</label>
      <div className="relative">
        <input
          id={id}
          name={name}
          type={visible ? 'text' : 'password'}
          autoComplete={autoComplete}
          required
          minLength={minLength}
          maxLength={128}
          className="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 pr-16 text-sm outline-none transition focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
        />
        <button
          type="button"
          className="absolute inset-y-0 right-3 text-xs font-medium text-slate-500 hover:text-slate-900"
          aria-label={visible ? 'Hide password' : 'Show password'}
          onClick={() => setVisible((current) => !current)}
        >
          {visible ? 'Hide' : 'Show'}
        </button>
      </div>
      {minLength && <p className="mt-1.5 text-xs text-slate-500">Use at least {minLength} characters.</p>}
    </div>
  )
}
