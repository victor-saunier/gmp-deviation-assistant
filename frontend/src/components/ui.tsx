import type { ReactNode } from 'react'
import type { Severity, Status } from '../api'

export function PageTitle({ title, sub, right }: { title: string; sub?: ReactNode; right?: ReactNode }) {
  return (
    <div className="flex items-end justify-between mb-5">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">{title}</h1>
        {sub && <p className="text-sm text-slate-500 mt-0.5">{sub}</p>}
      </div>
      {right}
    </div>
  )
}

export function Card({ title, right, children, className = '' }:
  { title?: ReactNode; right?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={`bg-white border border-slate-200 rounded-md ${className}`}>
      {title && (
        <div className="flex items-center justify-between px-4 py-2.5 border-b border-slate-200">
          <h2 className="text-sm font-semibold text-slate-700">{title}</h2>
          {right}
        </div>
      )}
      <div className="p-4">{children}</div>
    </section>
  )
}

const tone = {
  grey: 'bg-slate-100 text-slate-700 ring-slate-300',
  blue: 'bg-blue-50 text-blue-800 ring-blue-200',
  green: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
  amber: 'bg-amber-50 text-amber-800 ring-amber-200',
  red: 'bg-red-50 text-red-800 ring-red-200',
}
export type Tone = keyof typeof tone

export function Badge({ children, color = 'grey' }: { children: ReactNode; color?: Tone }) {
  return (
    <span className={`inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium ring-1 ring-inset ${tone[color]}`}>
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
  return <Badge color={color}>{label}</Badge>
}

const sevTone: Record<Severity, Tone> = { minor: 'grey', major: 'amber', critical: 'red' }
export function SeverityBadge({ severity }: { severity: Severity | null | undefined }) {
  if (!severity) return <span className="text-slate-400">–</span>
  return <Badge color={sevTone[severity]}>{severity}</Badge>
}

export function Button({ children, variant = 'primary', ...props }:
  React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' | 'danger' }) {
  const look = {
    primary: 'bg-[#1e3a5f] text-white hover:bg-[#2a4d7a]',
    secondary: 'bg-white text-slate-700 ring-1 ring-inset ring-slate-300 hover:bg-slate-50',
    danger: 'bg-white text-red-700 ring-1 ring-inset ring-red-300 hover:bg-red-50',
  }[variant]
  return (
    <button {...props}
      className={`inline-flex items-center gap-2 rounded px-3 py-1.5 text-sm font-medium disabled:opacity-50 disabled:cursor-not-allowed ${look} ${props.className ?? ''}`}>
      {children}
    </button>
  )
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="block text-sm font-medium text-slate-700 mb-1">{label}</span>
      {children}
      {hint && <span className="block text-xs text-slate-500 mt-1">{hint}</span>}
    </label>
  )
}

export const inputCls =
  'block w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-200 focus:border-blue-400'

export function ErrorBox({ children }: { children: ReactNode }) {
  if (!children) return null
  return <div className="rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{children}</div>
}

export function Spinner() {
  return <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-r-transparent" />
}
