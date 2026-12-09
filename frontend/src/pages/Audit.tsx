import { Fragment, useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api, localTime, type AuditEntry, type VerifyResult } from '../api'
import { Badge, Button, Card, ErrorBox, PageTitle, Spinner } from '../components/ui'
import { EVENT_LABELS } from '../labels'

function summary(e: AuditEntry): string {
  const p = e.payload as Record<string, unknown>
  switch (e.event) {
    case 'deviation_created': { const t = String(p.description ?? ''); return t.length > 90 ? `${t.slice(0, 90)}…` : t }
    case 'ai_draft_created': {
      const d = p.draft as Record<string, unknown> | null
      const what = d?.insufficient_evidence ? 'abstained' : `${d?.severity} / ${d?.root_cause_category}`
      return `${what} · ${p.prompt_version} · ${(p.retrieved as string[] | undefined)?.length ?? 0} passages`
    }
    case 'ai_draft_failed': return String(p.error ?? '')
    case 'decision_corrected':
    case 'review_decision': {
      const changed = (p.changed_fields as string[] | null)?.join(', ')
      return [p.corrects_decision_id && `corrects decision #${p.corrects_decision_id} (${p.previous_action})`,
        p.action, changed && `changed: ${changed}`, p.reason && `reason: ${p.reason}`]
        .filter(Boolean).join(' · ')
    }
    default: return ''
  }
}

export default function Audit() {
  const [entries, setEntries] = useState<AuditEntry[] | null>(null)
  const [verify, setVerify] = useState<VerifyResult | null>(null)
  const [checking, setChecking] = useState(false)
  const [open, setOpen] = useState<number | null>(null)
  const [error, setError] = useState('')

  useEffect(() => { api.audit().then(setEntries).catch((e) => setError(e.message)) }, [])

  async function runVerify() {
    setChecking(true)
    try { setVerify(await api.verify()) } catch (e) { setError((e as Error).message) }
    setChecking(false)
  }

  const broken = verify && !verify.ok ? verify.broken_seq : null

  return (
    <div className="space-y-5">
      <PageTitle title="Audit trail"
        sub="Append-only. Each entry stores a SHA-256 hash of its content and of the entry before it."
        right={
          <div className="flex gap-2">
            <a href="/api/audit/export?format=csv"><Button variant="secondary" type="button">Export CSV</Button></a>
            <a href="/api/audit/export?format=json"><Button variant="secondary" type="button">Export JSON</Button></a>
            <Button onClick={runVerify} disabled={checking}>{checking && <Spinner />} Verify chain</Button>
          </div>
        } />

      <ErrorBox>{error}</ErrorBox>
      {verify && (verify.ok ? (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-900">
          ✓ <strong>Chain intact.</strong> All {verify.checked} entries were recomputed and every link matches:
          nothing was changed or removed since it was written.
        </div>
      ) : (
        <div className="rounded border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-900">
          ✗ <strong>Chain broken at entry #{verify.broken_seq}</strong>: {verify.problem}.
          The {verify.checked} entries before it are intact.
        </div>
      ))}

      <Card>
        {!entries ? <p className="text-sm text-slate-500">Loading…</p> : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-slate-500 border-b border-slate-200">
                <th className="py-2 pr-3">#</th><th className="py-2 pr-3">Time</th><th className="py-2 pr-3">Event</th>
                <th className="py-2 pr-3">Deviation</th><th className="py-2 pr-3">Who</th><th className="py-2 pr-3">Details</th>
                <th className="py-2">Hash</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((e) => (
                <Fragment key={e.seq}>
                  <tr onClick={() => setOpen(open === e.seq ? null : e.seq)}
                    className={`border-b border-slate-100 align-top cursor-pointer hover:bg-slate-50 ${broken === e.seq ? 'bg-red-50' : ''}`}>
                    <td className="py-2 pr-3 font-mono text-xs text-slate-500">{e.seq}</td>
                    <td className="py-2 pr-3 whitespace-nowrap text-slate-600">{localTime(e.ts)}</td>
                    <td className="py-2 pr-3 whitespace-nowrap">
                      {broken === e.seq ? <Badge color="red">{EVENT_LABELS[e.event] ?? e.event}</Badge> : (EVENT_LABELS[e.event] ?? e.event)}
                    </td>
                    <td className="py-2 pr-3 whitespace-nowrap">
                      {e.deviation_id && <Link to={`/deviations/${e.deviation_id}`} onClick={(ev) => ev.stopPropagation()}
                        className="text-blue-700 hover:underline font-mono text-xs">{e.deviation_id}</Link>}
                    </td>
                    <td className="py-2 pr-3 whitespace-nowrap">{e.actor}</td>
                    <td className="py-2 pr-3 text-slate-600">{summary(e)}</td>
                    <td className="py-2 font-mono text-xs text-slate-400" title={e.hash}>{e.hash.slice(0, 10)}…</td>
                  </tr>
                  {open === e.seq && (
                    <tr className="bg-slate-50 border-b border-slate-200">
                      <td colSpan={7} className="p-3">
                        <div className="font-mono text-[11px] text-slate-500 mb-2">
                          previous: {e.prev_hash}<br />this entry: {e.hash}
                        </div>
                        <pre className="text-[11px] whitespace-pre-wrap text-slate-700 max-h-80 overflow-auto">{JSON.stringify(e.payload, null, 2)}</pre>
                      </td>
                    </tr>
                  )}
                </Fragment>
              ))}
              {!entries.length && <tr><td colSpan={7} className="py-4 text-slate-500">No entries yet.</td></tr>}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  )
}
