import { NavLink, Outlet } from 'react-router'

const nav = [
  { to: '/deviations', label: 'Deviations' },
  { to: '/new', label: 'New deviation' },
  { to: '/audit', label: 'Audit trail' },
  { to: '/results', label: 'Evaluation' },
]

export default function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-[#1e3a5f] text-white">
        <div className="mx-auto max-w-7xl px-6 flex items-center h-14 gap-10">
          <div className="flex items-baseline gap-3">
            <span className="font-semibold tracking-tight">GMP Deviation Assistant</span>
            <span className="text-xs text-slate-300">Helvion Injectables AG (fictional)</span>
          </div>
          <nav className="flex gap-1 text-sm">
            {nav.map((n) => (
              <NavLink key={n.to} to={n.to}
                className={({ isActive }) =>
                  `px-3 py-1.5 rounded ${isActive ? 'bg-white/15 text-white' : 'text-slate-300 hover:text-white'}`}>
                {n.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main className="flex-1 mx-auto w-full max-w-7xl px-6 py-6">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 text-xs text-slate-500">
        <div className="mx-auto max-w-7xl px-6 py-3">
          Decision support only: the AI drafts, a qualified person decides. Fictional data.
          Inspired by GAMP 5 and EU GMP draft Annex 22; not a validated system.
        </div>
      </footer>
    </div>
  )
}
