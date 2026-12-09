import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api, type DeviationRow } from '../api'
import { actionLabel } from '../labels'
import { Badge, Button, Card, ErrorBox, PageTitle, SeverityBadge, StatusBadge } from '../components/ui'

export default function Deviations() {
  const [rows, setRows] = useState<DeviationRow[] | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { api.listDeviations().then(setRows).catch((e) => setError(e.message)) }, [])

  return (
    <div>
      <PageTitle title="Deviations" sub="AI proposal and reviewer decision for every recorded deviation."
        right={<Link to="/new"><Button>New deviation</Button></Link>} />
      <ErrorBox>{error}</ErrorBox>
      <Card>
        {!rows ? <p className="text-sm text-slate-500">Loading…</p> : (
          <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wide text-slate-500 border-b border-slate-200">
                <th className="py-2 pr-3">ID</th><th className="py-2 pr-3">Event date</th><th className="py-2 pr-3">Area</th>
                <th className="py-2 pr-3">Description</th><th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">AI severity</th><th className="py-2 pr-3">AI root cause</th><th className="py-2">Decision</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id} className="border-b border-slate-100 hover:bg-slate-50 align-top">
                  <td className="py-2 pr-3 whitespace-nowrap">
                    <Link to={`/deviations/${r.id}`} className="font-mono text-xs text-blue-700 hover:underline">{r.id}</Link>
                  </td>
                  <td className="py-2 pr-3 whitespace-nowrap">{r.date}</td>
                  <td className="py-2 pr-3 whitespace-nowrap">{r.area.replace(/_/g, ' ')}</td>
                  <td className="py-2 pr-3 text-slate-600 max-w-md truncate" title={r.description}>{r.description}</td>
                  <td className="py-2 pr-3"><StatusBadge status={r.status} /></td>
                  <td className="py-2 pr-3">{r.ai_abstained ? <Badge color="amber">abstained</Badge> : <SeverityBadge severity={r.ai_severity} />}</td>
                  <td className="py-2 pr-3">{r.ai_root_cause ?? <span className="text-slate-400">–</span>}</td>
                  <td className="py-2">{r.decision
                    ? <><div className="whitespace-nowrap">{actionLabel[r.decision]}</div><div className="text-xs text-slate-500">{r.reviewer}</div></>
                    : <span className="text-slate-400">–</span>}</td>
                </tr>
              ))}
              {!rows.length && <tr><td colSpan={8} className="py-4 text-slate-500">No deviations yet. <Link to="/new" className="text-blue-700 hover:underline">Record one</Link>.</td></tr>}
            </tbody>
          </table>
          </div>
        )}
      </Card>
    </div>
  )
}
