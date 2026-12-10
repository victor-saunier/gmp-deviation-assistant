import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  api, ApiError, localTime, SEVERITIES, SIX_M,
  type Action, type AuditEntry, type DeviationDetail, type Evidence, type InvestigationDraft, type Passage, type QuoteChecks,
  type PassageRef,
} from '../api'
import {
  Badge, Button, Card, ErrorBox, Field, inputCls, PageTitle, SeverityBadge,
  Spinner, StatusBadge,
} from '../components/ui'
import CitationEditor from '../components/CitationEditor'
import PassageText from '../components/PassageText'
import { actionLabel, EVENT_LABELS, ruleIds } from '../labels'

export default function Review() {
  const { id = '' } = useParams()
  const [data, setData] = useState<DeviationDetail | null>(null)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState<string | null>(null)

  const load = useCallback(() => {
    api.getDeviation(id).then(setData).catch((e) => setError(e.message))
  }, [id])
  useEffect(load, [load])

  // While the AI drafts in the background, ask the API again every 3 seconds.
  const status = data?.deviation.status
  useEffect(() => {
    if (status !== 'drafting') return
    const t = setInterval(load, 3000)
    return () => clearInterval(t)
  }, [status, load])

  if (error) return <ErrorBox>{error}</ErrorBox>
  if (!data) return <p className="text-sm text-slate-500">Loading…</p>
  const { deviation: d, draft, decision, passages } = data
  const ai = draft?.draft ?? null

  return (
    <div className="space-y-5">
      <PageTitle
        crumb={<><Link to="/deviations" className="hover:text-slate-700 hover:underline">Deviations</Link> / {d.id}</>}
        title={d.id}
        sub={<>{d.area.replace(/_/g, ' ')} · {d.product || 'no product'} · batch {d.batch || '–'} · event {d.date} · reported by {d.reporter}</>}
        right={<StatusBadge status={d.status} />}
      />

      <Card title="Deviation report">
        <p className="text-sm whitespace-pre-line">{d.description}</p>
        {d.immediate_actions && (
          <>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mt-4 mb-1">Immediate actions</h3>
            <p className="text-sm whitespace-pre-line">{d.immediate_actions}</p>
          </>
        )}
      </Card>

      <DraftControls data={data} onChange={load} />

      {ai && draft && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 items-start">
          <Card title="AI draft" right={<Badge color="blue">AI proposal · prompt {draft.run.prompt_version?.replace('investigation_', '').replace('_', '.')}</Badge>}>
            <DraftView draft={ai} checks={data.quote_checks} selected={selected} onCite={setSelected} />
            <RunDetails draft={draft} />
          </Card>
          <PassagePanel passages={passages} selected={selected} onSelect={setSelected}
            highlight={ruleIds(ai.severity_justification?.text, decision?.final?.severity_justification?.text, decision?.reason ?? '')} />
        </div>
      )}

      {ai && d.status === 'draft_ready' && <DecisionForm id={d.id} ai={ai} retrieved={draft?.run.retrieved ?? []} onDone={load} />}
      {ai && decision && <Comparison ai={ai} decision={decision} />}
      {ai && decision && ['approved', 'rejected'].includes(d.status) && draft && decision.draft_id === draft.id && (
        <CorrectDecision id={d.id} ai={ai} decision={decision} retrieved={draft.run.retrieved ?? []} onDone={load} />
      )}

      <Card title="Audit trail for this deviation"
        right={<Link to="/audit" className="text-xs text-blue-700 hover:underline">Full audit trail →</Link>}>
        <AuditMini entries={data.audit} />
      </Card>
    </div>
  )
}

function DraftControls({ data, onChange }: { data: DeviationDetail; onChange: () => void }) {
  const { deviation: d, draft } = data
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function start() {
    setBusy(true)
    setError('')
    try { await api.investigate(d.id); onChange() } catch (e) { setError((e as Error).message) }
    setBusy(false)
  }
  if (d.status === 'drafting') {
    return (
      <div className="flex items-center gap-3 rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 text-sm text-blue-900">
        <Spinner /> The AI is searching the SOPs, past deviations and regulations and writing a draft.
        This takes 1 to 2 minutes with the local model, longer if the GPU is busy; the page updates by itself.
      </div>
    )
  }
  if (!['new', 'draft_failed', 'rejected'].includes(d.status)) return null
  return (
    <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-5 py-3 shadow-sm">
      <div className="text-sm">
        {d.status === 'new' && 'No AI draft yet.'}
        {d.status === 'draft_failed' && <span className="text-red-700">The AI draft failed: {draft?.error}</span>}
        {d.status === 'rejected' && 'The last draft was rejected. You can ask the AI for a new one.'}
      </div>
      <div className="flex items-center gap-3">
        <ErrorBox>{error}</ErrorBox>
        <Button onClick={start} disabled={busy}>{busy && <Spinner />} {d.status === 'new' ? 'Draft investigation' : 'Draft again'}</Button>
      </div>
    </div>
  )
}

function Cites({ ids, selected, onCite }: { ids: string[]; selected: string | null; onCite: (id: string) => void }) {
  return (
    <span className="inline-flex flex-wrap gap-1 ml-1 align-middle">
      {ids.map((c) => (
        <button key={c} type="button" onClick={() => onCite(c)}
          className={`rounded px-1.5 py-0.5 text-[11px] font-mono ring-1 ring-inset ${selected === c
            ? 'bg-blue-700 text-white ring-blue-700' : 'bg-blue-50 text-blue-800 ring-blue-200 hover:bg-blue-100'}`}>
          {c}
        </button>
      ))}
    </span>
  )
}

// v4.5: the quoted sentence under each citation. ✓ = code found it in the passage;
// ⚠ = not found, so the reviewer checks this citation (closest real sentence shown)
function Quotes({ evidence, checks }: { evidence?: Evidence[]; checks?: QuoteChecks }) {
  if (!evidence?.length) return null
  return (
    <span className="mt-1 block space-y-0.5">
      {evidence.map((e, i) => {
        const c = checks?.[`${e.citation}|${e.quote}`]
        return (
          <span key={i} className="block text-xs text-slate-500">
            {c && (c.verified
              ? <span className="text-emerald-600" title="Quote found in the cited passage">✓ </span>
              : <span className="text-amber-600" title="Quote not found in the cited passage: check it">⚠ </span>)}
            <span className="font-mono">{e.citation}</span>: “{e.quote}”
            {c && !c.verified && c.hint && (
              <span className="block pl-4 text-amber-700">Not found there. Closest sentence: “{c.hint}”</span>
            )}
          </span>
        )
      })}
    </span>
  )
}

// Removing a citation in the editor also removes its quote
function withCitations<T extends { citations: string[]; evidence?: Evidence[] }>(x: T, ids: string[]): T {
  return { ...x, citations: ids, evidence: x.evidence?.filter((e) => ids.includes(e.citation)) }
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="py-2.5 border-b border-slate-100 last:border-0">
      <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1">{label}</div>
      <div className="text-sm">{children}</div>
    </div>
  )
}

export function DraftView({ draft, checks, selected, onCite }:
  { draft: InvestigationDraft; checks?: QuoteChecks; selected: string | null; onCite: (id: string) => void }) {
  if (draft.insufficient_evidence) {
    return (
      <div>
        <div className="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900 mb-3">
          The AI <strong>abstained</strong>: the report lacks facts needed to classify it (or is out of scope), so it did not guess.
        </div>
        <Row label="Missing information">
          <ul className="list-disc pl-5 space-y-1">{draft.missing_information.map((m, i) => <li key={i}>{m}</li>)}</ul>
        </Row>
        <Row label="Confidence">{draft.confidence}</Row>
      </div>
    )
  }
  return (
    <div>
      <Row label="Severity">
        <SeverityBadge severity={draft.severity} />
        {draft.severity_justification && (
          <p className="mt-1">{draft.severity_justification.text}
            <Cites ids={draft.severity_justification.citations} selected={selected} onCite={onCite} />
            <Quotes evidence={draft.severity_justification.evidence} checks={checks} /></p>
        )}
      </Row>
      <Row label="Root cause (6M)">
        <Badge>{draft.root_cause_category}</Badge>
        {draft.root_cause_hypothesis && (
          <p className="mt-1">{draft.root_cause_hypothesis.text}
            <Cites ids={draft.root_cause_hypothesis.citations} selected={selected} onCite={onCite} />
            <Quotes evidence={draft.root_cause_hypothesis.evidence} checks={checks} /></p>
        )}
      </Row>
      <Row label="Similar past deviations">
        {draft.similar_past_deviations.length
          ? <Cites ids={draft.similar_past_deviations} selected={selected} onCite={onCite} />
          : <span className="text-slate-400">None found</span>}
      </Row>
      <Row label="Proposed CAPA">
        <ul className="space-y-2">
          {draft.proposed_capa.map((c, i) => (
            <li key={i}>
              <Badge color={c.type === 'corrective' ? 'amber' : 'blue'}>{c.type}</Badge>{' '}
              {c.action}<Cites ids={c.citations} selected={selected} onCite={onCite} />
              <Quotes evidence={c.evidence} checks={checks} />
            </li>
          ))}
        </ul>
      </Row>
      <Row label="AI confidence">{draft.confidence}</Row>
    </div>
  )
}

function RunDetails({ draft }: { draft: NonNullable<DeviationDetail['draft']> }) {
  const r = draft.run
  return (
    <details className="mt-3 text-xs text-slate-500">
      <summary className="cursor-pointer select-none">Run details (recorded in the audit trail)</summary>
      <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
        <dt>Model</dt><dd className="font-mono">{r.provider} · {r.model}</dd>
        <dt>Prompt version</dt><dd className="font-mono">{r.prompt_version}</dd>
        <dt>Steps / time</dt><dd>{r.steps} LLM calls · {r.latency_s} s</dd>
        <dt>Tokens</dt><dd>{r.prompt_tokens} in / {r.completion_tokens} out</dd>
        <dt>Passages retrieved</dt><dd className="font-mono break-words">{r.retrieved?.join(', ')}</dd>
        <dt>Drafted</dt><dd>{localTime(draft.created_at)}</dd>
      </dl>
    </details>
  )
}

function PassagePanel({ passages, selected, onSelect, highlight }:
  { passages: Record<string, Passage>; selected: string | null; onSelect: (id: string) => void; highlight: Set<string> }) {
  const refs = useRef<Record<string, HTMLDivElement | null>>({})
  useEffect(() => {
    if (selected) refs.current[selected]?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [selected])
  const ids = Object.keys(passages)
  return (
    <Card title={`Cited passages (${ids.length})`}
      right={<span className="text-xs text-slate-500">Click a citation to highlight its source{highlight.size > 0 && <> · rule <span className="bg-yellow-100 px-1">{[...highlight].join(', ')}</span> marked</>}</span>}>
      <div className="space-y-3 max-h-[70vh] overflow-y-auto pr-1">
        {ids.map((cid) => {
          const p = passages[cid]
          return (
            <div key={cid} ref={(el) => { refs.current[cid] = el }} onClick={() => onSelect(cid)}
              className={`rounded-md border p-3 cursor-pointer transition-colors ${selected === cid
                ? 'border-blue-400 bg-blue-50 ring-2 ring-blue-200' : 'border-slate-200 hover:border-slate-300'}`}>
              <div className="flex items-baseline justify-between gap-2 mb-1">
                <span className="font-mono text-xs font-semibold text-blue-800">{cid}</span>
                <span className="text-[11px] text-slate-500">v{p.version}</span>
              </div>
              <div className="text-xs font-medium text-slate-700 mb-1">{p.title} — {p.heading}</div>
              <PassageText text={p.text} highlight={highlight} />
            </div>
          )
        })}
        {!ids.length && <p className="text-sm text-slate-500">No passages cited.</p>}
      </div>
    </Card>
  )
}

function CorrectDecision({ id, ai, decision, retrieved, onDone }: {
  id: string; ai: InvestigationDraft; decision: NonNullable<DeviationDetail['decision']>; retrieved: string[]; onDone: () => void
}) {
  const [open, setOpen] = useState(false)
  if (!open) {
    return (
      <div className="flex items-center justify-between gap-4 rounded-lg border border-slate-200 bg-white px-5 py-3 text-sm shadow-sm">
        <span className="text-slate-600">
          A recorded decision is never changed. If it contains a mistake, record a correction: a new decision with a reason
          that supersedes it. Both stay in the record and the audit trail.
        </span>
        <Button variant="secondary" onClick={() => setOpen(true)}>Correct this decision</Button>
      </div>
    )
  }
  return (
    <DecisionForm id={id} ai={ai} retrieved={retrieved} onDone={() => { setOpen(false); onDone() }} onCancel={() => setOpen(false)}
      correction={{ id: decision.id, action: decision.action, final: decision.final }} />
  )
}

function DecisionForm({ id, ai, retrieved, onDone, correction, onCancel }: {
  id: string; ai: InvestigationDraft; retrieved: string[]; onDone: () => void
  correction?: { id: number; action: Action; final: InvestigationDraft | null }; onCancel?: () => void
}) {
  const [reviewer, setReviewer] = useState('')
  const [action, setAction] = useState<Action>(correction?.action ?? 'approve')
  const [reason, setReason] = useState('')
  const [edited, setEdited] = useState<InvestigationDraft>(() => structuredClone(correction?.final ?? ai))
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const needsReason = action !== 'approve' || !!correction

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await api.decide(id, { reviewer, action, reason, ...(action === 'edit_approve' ? { final: edited } : {}),
        ...(correction ? { corrects: correction.id } : {}) })
      onDone()
    } catch (err) {
      setError(err instanceof ApiError ? err.message : String(err))
      setBusy(false)
    }
  }

  const choices: [Action, string, string][] = [
    ['approve', 'Approve', 'The draft is correct as written.'],
    ...(!ai.insufficient_evidence
      ? [['edit_approve', 'Edit then approve', 'Correct the draft, then approve your version.'] as [Action, string, string]]
      : []),
    ['reject', 'Reject', 'The draft is not usable.'],
  ]

  return (
    <form onSubmit={submit}>
      <Card title={<span className="flex items-center gap-2">{correction ? `Correct decision #${correction.id}` : 'Reviewer decision'}<Badge color="green">Human</Badge></span>}
        right={<span className="text-xs text-slate-500">{correction
          ? 'Starts from the recorded decision; the reason for the correction is required'
          : 'A qualified person decides; the AI draft stays on record unchanged'}</span>}>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
          {choices.map(([value, label, help]) => (
            <label key={value} className={`rounded-lg border p-3 cursor-pointer transition-colors ${action === value ? 'border-blue-400 bg-blue-50 ring-1 ring-blue-200' : 'border-slate-200 hover:border-slate-300'}`}>
              <div className="flex items-center gap-2 text-sm font-medium">
                <input type="radio" name="action" checked={action === value} onChange={() => setAction(value)} />
                {label}
              </div>
              <div className="text-xs text-slate-500 mt-1 ml-5">{help}</div>
            </label>
          ))}
        </div>

        {action === 'edit_approve' && <EditDraft value={edited} onChange={setEdited} retrieved={retrieved} />}

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Field label="Reviewer name" hint="Typed name; no login in this demo">
            <input required className={inputCls} value={reviewer} onChange={(e) => setReviewer(e.target.value)} />
          </Field>
          <div className="md:col-span-2">
            <Field label={needsReason ? 'Reason (required)' : 'Comment (optional)'}>
              <textarea rows={2} required={needsReason} className={inputCls} value={reason}
                onChange={(e) => setReason(e.target.value)} />
            </Field>
          </div>
        </div>
        <div className="mt-4 flex items-center justify-end gap-3">
          <ErrorBox>{error}</ErrorBox>
          {onCancel && <Button type="button" variant="secondary" onClick={onCancel}>Cancel</Button>}
          <Button type="submit" variant={action === 'reject' ? 'danger' : 'primary'} disabled={busy}>
            {busy && <Spinner />} {correction ? 'Record correction' : 'Record decision'}
          </Button>
        </div>
      </Card>
    </form>
  )
}

function EditDraft({ value, onChange, retrieved }:
  { value: InvestigationDraft; onChange: (d: InvestigationDraft) => void; retrieved: string[] }) {
  const [index, setIndex] = useState<PassageRef[]>([])
  useEffect(() => { api.passageIndex().then(setIndex).catch(() => setIndex([])) }, [])
  const set = (patch: Partial<InvestigationDraft>) => onChange({ ...value, ...patch })
  const cite = { index, retrieved }
  return (
    <div className="mb-4 rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <Field label="Severity">
          <select className={inputCls} value={value.severity ?? ''}
            onChange={(e) => set({ severity: e.target.value as InvestigationDraft['severity'] })}>
            {SEVERITIES.map((s) => <option key={s}>{s}</option>)}
          </select>
        </Field>
        <Field label="Root cause category (6M)">
          <select className={inputCls} value={value.root_cause_category ?? ''}
            onChange={(e) => set({ root_cause_category: e.target.value as InvestigationDraft['root_cause_category'] })}>
            {SIX_M.map((s) => <option key={s}>{s}</option>)}
          </select>
        </Field>
      </div>
      {value.severity_justification && (
        <div>
          <Field label="Severity justification">
            <textarea rows={2} className={inputCls} value={value.severity_justification.text}
              onChange={(e) => set({ severity_justification: { ...value.severity_justification!, text: e.target.value } })} />
          </Field>
          <CitationEditor {...cite} value={value.severity_justification.citations}
            onChange={(c) => set({ severity_justification: withCitations(value.severity_justification!, c) })} />
        </div>
      )}
      {value.root_cause_hypothesis && (
        <div>
          <Field label="Root-cause hypothesis">
            <textarea rows={2} className={inputCls} value={value.root_cause_hypothesis.text}
              onChange={(e) => set({ root_cause_hypothesis: { ...value.root_cause_hypothesis!, text: e.target.value } })} />
          </Field>
          <CitationEditor {...cite} value={value.root_cause_hypothesis.citations}
            onChange={(c) => set({ root_cause_hypothesis: withCitations(value.root_cause_hypothesis!, c) })} />
        </div>
      )}
      {value.proposed_capa.map((c, i) => {
        const setCapa = (patch: Partial<typeof c>) =>
          set({ proposed_capa: value.proposed_capa.map((x, j) => j === i ? { ...x, ...patch } : x) })
        return (
          <div key={i}>
            <Field label={`CAPA ${i + 1} (${c.type})`}>
              <textarea rows={2} className={inputCls} value={c.action} onChange={(e) => setCapa({ action: e.target.value })} />
            </Field>
            <CitationEditor {...cite} value={c.citations} onChange={(ids) => setCapa(withCitations(c, ids))} />
          </div>
        )
      })}
      <p className="text-xs text-slate-500">
        Change text, category, severity and citations. ★ marks sections the AI retrieved in this run; any section of the SOPs,
        regulations or past deviations can be cited. The AI draft stays on record unchanged.
      </p>
    </div>
  )
}

const FIELD_LABELS: Record<string, string> = {
  severity: 'Severity', severity_justification: 'Severity justification',
  root_cause_category: 'Root cause (6M)', root_cause_hypothesis: 'Root-cause hypothesis',
  proposed_capa: 'Proposed CAPA', similar_past_deviations: 'Similar past deviations',
  insufficient_evidence: 'Abstained', missing_information: 'Missing information', confidence: 'Confidence',
}

function show(field: string, d: InvestigationDraft | null): React.ReactNode {
  if (!d) return <span className="text-slate-400">–</span>
  const v = d[field as keyof InvestigationDraft]
  if (field === 'severity') return <SeverityBadge severity={d.severity} />
  if (field === 'proposed_capa') return <ul className="list-disc pl-4">{d.proposed_capa.map((c, i) => <li key={i}>{c.action}<span className="ml-1 font-mono text-[11px] text-blue-800">[{c.citations.join(', ')}]</span></li>)}</ul>
  if (v && typeof v === 'object' && 'text' in v) return <>{v.text}<span className="ml-1 font-mono text-[11px] text-blue-800">[{v.citations.join(', ')}]</span></>
  if (Array.isArray(v)) return v.join(', ') || '–'
  return String(v ?? '–')
}

function Comparison({ ai, decision }: { ai: InvestigationDraft; decision: NonNullable<DeviationDetail['decision']> }) {
  const changed = new Set(decision.changed_fields ?? [])
  const rows = ai.insufficient_evidence
    ? ['insufficient_evidence', 'missing_information']
    : ['severity', 'root_cause_category', 'severity_justification', 'root_cause_hypothesis', 'proposed_capa']
  const color = decision.action === 'reject' ? 'red' : decision.action === 'edit_approve' ? 'amber' : 'green'
  return (
    <Card title="AI proposed / Human decided"
      right={<Badge color={color}>{actionLabel[decision.action]} by {decision.reviewer} · {localTime(decision.created_at)}</Badge>}>
      {decision.corrects_id && (
        <p className="text-sm mb-2"><Badge color="blue">Correction</Badge> supersedes decision #{decision.corrects_id} (shown below).</p>
      )}
      {decision.reason && (
        <p className="text-sm mb-3"><span className="font-medium">Reason: </span>{decision.reason}</p>
      )}
      <div className="overflow-hidden rounded-md border border-slate-200">
      <table className="data-table">
        <thead>
          <tr>
            <th className="w-48">Field</th><th>AI proposed</th><th>Human decided</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((f) => (
            <tr key={f} className={changed.has(f) ? 'bg-amber-50' : ''}>
              <td className="font-medium text-slate-600">{FIELD_LABELS[f]}{changed.has(f) && <span className="ml-1 text-amber-700">(changed)</span>}</td>
              <td>{show(f, ai)}</td>
              <td>{decision.action === 'reject' ? <span className="text-red-700">Rejected</span> : show(f, decision.final)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
      {!!decision.history?.length && (
        <div className="mt-4 border-t border-slate-200 pt-3">
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Superseded decisions (kept on record)</h3>
          <ul className="space-y-1.5 text-sm text-slate-500">
            {decision.history.map((h) => (
              <li key={h.id}>
                <span className="font-mono text-xs">#{h.id}</span> {actionLabel[h.action]} by {h.reviewer} · {localTime(h.created_at)}
                {h.final && <> · <span className="line-through">{h.final.severity ?? 'abstained'} / {h.final.root_cause_category ?? '–'}</span></>}
                {h.reason && <> · reason: {h.reason}</>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  )
}

function AuditMini({ entries }: { entries: AuditEntry[] }) {
  return (
    <ol className="space-y-1.5 text-sm">
      {entries.map((e) => (
        <li key={e.seq} className="flex gap-3">
          <span className="font-mono text-xs text-slate-400 w-10 shrink-0">#{e.seq}</span>
          <span className="text-slate-500 w-44 shrink-0 whitespace-nowrap">{localTime(e.ts)}</span>
          <span className="font-medium">{EVENT_LABELS[e.event] ?? e.event}</span>
          <span className="text-slate-500">by {e.actor}</span>
          <span className="ml-auto font-mono text-xs text-slate-400" title={e.hash}>{e.hash.slice(0, 12)}…</span>
        </li>
      ))}
    </ol>
  )
}
