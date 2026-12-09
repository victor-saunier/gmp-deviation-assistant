import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { api, type DeviationRow } from '../api'
import { actionLabel } from '../labels'
import { Badge, Button, Card, ErrorBox, PageTitle, SeverityBadge, StatusBadge } from '../components/ui'

export default function Deviations() {
  const navigate = useNavigate()
  const [rows, setRows] = useState<DeviationRow[] | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { api.listDeviations().then(setRows).catch((e) => setError(e.message)) }, [])

  return (
    <div>
      <PageTitle title="Deviations" sub="AI proposal and reviewer decision for every recorded deviation."
        right={<Link to="/new"><Button>New deviation</Button></Link>} />
      <ErrorBox>{error}</ErrorBox>
      <Card flush>
        {!rows ? <p className="p-5 text-sm text-slate-500">Loading…</p> : (
          <div className="overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th><th>Event date</th><th>Area</th><th>Description</th><th>Status</th>
                <th>AI severity</th><th>AI root cause</th><th>Decision</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                // The whole row opens the deviation; the ID link stays for keyboard users.
                <tr key={r.id} onClick={() => navigate(`/deviations/${r.id}`)}
                  className="cursor-pointer transition-colors hover:bg-blue-50/50">
                  <td className="whitespace-nowrap">
                    <Link to={`/deviations/${r.id}`} onClick={(e) => e.stopPropagation()}
                      className="font-mono text-xs font-medium text-blue-700 hover:underline">{r.id}</Link>
                  </td>
                  <td className="whitespace-nowrap text-slate-600 tabular-nums">{r.date}</td>
                  <td className="whitespace-nowrap capitalize">{r.area.replace(/_/g, ' ')}</td>
                  <td className="text-slate-600 min-w-64" title={r.description}><div className="line-clamp-2">{r.description}</div></td>
                  <td><StatusBadge status={r.status} /></td>
                  <td>{r.ai_abstained ? <Badge color="amber">Abstained</Badge> : <SeverityBadge severity={r.ai_severity} />}</td>
                  <td>{r.ai_root_cause ?? <span className="text-slate-400">–</span>}</td>
                  <td>{r.decision
                    ? <><div className="whitespace-nowrap">{actionLabel[r.decision]}</div><div className="text-xs text-slate-500">{r.reviewer}</div></>
                    : <span className="text-slate-400">–</span>}</td>
                </tr>
              ))}
              {!rows.length && <tr><td colSpan={8} className="text-slate-500">No deviations yet. <Link to="/new" className="text-blue-700 hover:underline">Record one</Link>.</td></tr>}
            </tbody>
          </table>
          </div>
        )}
      </Card>
    </div>
  )
}
