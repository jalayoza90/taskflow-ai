import { NavLink, Outlet } from 'react-router-dom'

const navigation = [
  { label: 'Overview', to: '/' },
  { label: 'Projects', to: '/projects' },
  { label: 'Tasks', to: '/tasks' },
]

export function AppLayout() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 md:flex">
      <aside className="border-b border-slate-200 bg-white p-5 md:min-h-screen md:w-60 md:border-b-0 md:border-r">
        <NavLink className="text-lg font-semibold tracking-tight" to="/">
          TaskFlow AI
        </NavLink>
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
