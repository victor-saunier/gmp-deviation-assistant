import { Link, NavLink, Outlet } from 'react-router'

const nav = [
  { to: '/deviations', label: 'Deviations' },
  { to: '/new', label: 'New deviation' },
  { to: '/audit', label: 'Audit trail' },
  { to: '/results', label: 'Evaluation' },
]

export default function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-10 bg-brand text-white shadow-md">
        <div className="mx-auto max-w-7xl px-6 flex items-center h-16 gap-10">
          <Link to="/deviations" className="flex items-center gap-3">
            <img src="/favicon.svg" alt="" className="h-8 w-8 rounded-md ring-1 ring-white/25" />
            <div className="leading-tight">
              <div className="font-semibold tracking-tight">GMP Deviation Assistant</div>
              <div className="text-[11px] text-slate-300">Helvion Injectables AG (fictional)</div>
            </div>
          </Link>
          <nav className="flex h-full gap-1 text-sm">
            {nav.map((n) => (
              <NavLink key={n.to} to={n.to}
                className={({ isActive }) =>
                  `flex items-center px-3 border-b-2 transition-colors ${isActive
                    ? 'border-white text-white font-medium' : 'border-transparent text-slate-300 hover:text-white'}`}>
                {n.label}
              </NavLink>
            ))}
          </nav>
          <span className="ml-auto hidden md:inline-flex items-center rounded-full bg-white/10 px-2.5 py-1 text-[11px] text-slate-200 ring-1 ring-inset ring-white/20">
            Decision support · AI drafts, a person decides
          </span>
        </div>
      </header>
      <main className="flex-1 mx-auto w-full max-w-7xl px-6 py-8">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 bg-white text-xs text-slate-500">
        <div className="mx-auto max-w-7xl px-6 py-4">
          Decision support only: the AI drafts, a qualified person decides. Fictional data.
          Inspired by GAMP 5 and EU GMP draft Annex 22; not a validated system.
        </div>
      </footer>
    </div>
  )
}
