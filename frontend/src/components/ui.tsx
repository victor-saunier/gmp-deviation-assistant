import type { ReactNode } from 'react'
import type { Severity, Status } from '../api'

export function PageTitle({ title, sub, right, crumb }:
  { title: ReactNode; sub?: ReactNode; right?: ReactNode; crumb?: ReactNode }) {
  return (
    <div className="mb-6">
      {crumb && <div className="mb-1 text-xs font-medium text-slate-500">{crumb}</div>}
      <div className="flex items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{title}</h1>
          {sub && <p className="text-sm text-slate-500 mt-1">{sub}</p>}
        </div>
        {right}
      </div>
    </div>
  )
}

// flush: no inner padding, so a table can run edge to edge inside the card.
export function Card({ title, right, children, className = '', flush = false }:
  { title?: ReactNode; right?: ReactNode; children: ReactNode; className?: string; flush?: boolean }) {
  return (
    <section className={`bg-white border border-slate-200 rounded-lg shadow-sm overflow-hidden ${className}`}>
      {title && (
        <div className="flex items-center justify-between gap-4 px-5 py-3 border-b border-slate-200 bg-slate-50/60">
          <h2 className="text-sm font-semibold text-slate-800">{title}</h2>
          {right}
        </div>
      )}
      <div className={flush ? '' : 'p-5'}>{children}</div>
    </section>
  )
}

const tone = {
  grey: 'bg-slate-100 text-slate-700 ring-slate-300/70',
  blue: 'bg-blue-50 text-blue-800 ring-blue-200',
  green: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  amber: 'bg-amber-50 text-amber-800 ring-amber-200',
  red: 'bg-red-50 text-red-800 ring-red-200',
}
const dotTone = {
  grey: 'bg-slate-400', blue: 'bg-blue-500', green: 'bg-emerald-500', amber: 'bg-amber-500', red: 'bg-red-500',
}
export type Tone = keyof typeof tone

export function Badge({ children, color = 'grey', dot = false }: { children: ReactNode; color?: Tone; dot?: boolean }) {
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${tone[color]}`}>
      {dot && <span className={`h-1.5 w-1.5 rounded-full ${dotTone[color]}`} />}
      {children}
    </span>
  )
}

const statusLook: Record<Status, [string, Tone]> = {
  new: ['New', 'grey'],
  drafting: ['AI drafting…', 'blue'],
  draft_ready: ['Awaiting review', 'amber'],
  draft_failed: ['AI draft failed', 'red'],
  approved: ['Approved', 'green'],
  rejected: ['Rejected', 'red'],
}
export function StatusBadge({ status }: { status: Status }) {
  const [label, color] = statusLook[status]
  return <Badge color={color} dot>{label}</Badge>
}

const sevTone: Record<Severity, Tone> = { minor: 'grey', major: 'amber', critical: 'red' }
export function SeverityBadge({ severity }: { severity: Severity | null | undefined }) {
  if (!severity) return <span className="text-slate-400">–</span>
  return <Badge color={sevTone[severity]}><span className="capitalize">{severity}</span></Badge>
}

export function Button({ children, variant = 'primary', ...props }:
  React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'danger' }) {
  const look = {
    primary: 'bg-brand text-white shadow-sm hover:bg-brand-600',
    secondary: 'bg-white text-slate-700 shadow-sm ring-1 ring-inset ring-slate-300 hover:bg-slate-50',
    danger: 'bg-white text-red-700 shadow-sm ring-1 ring-inset ring-red-300 hover:bg-red-50',
  }[variant]
  return (
    <button {...props}
      className={`inline-flex h-9 items-center gap-2 whitespace-nowrap rounded-md px-3.5 text-sm font-medium transition-colors
        focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-500
        disabled:opacity-50 disabled:cursor-not-allowed ${look} ${props.className ?? ''}`}>
      {children}
    </button>
  )
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="block text-sm font-medium text-slate-700 mb-1.5">{label}</span>
      {children}
      {hint && <span className="block text-xs text-slate-500 mt-1">{hint}</span>}
    </label>
  )
}

export const inputCls =
  'block w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm shadow-sm placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-200 focus:border-blue-500'

export function ErrorBox({ children }: { children: ReactNode }) {
  if (!children) return null
  return <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{children}</div>
}

export function Spinner() {
  return <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent" />
}
