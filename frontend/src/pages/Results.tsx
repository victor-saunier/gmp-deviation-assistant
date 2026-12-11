import { useEffect, useState } from 'react'
import { api, type EvalRun, type Share } from '../api'
import { Badge, Card, ErrorBox, PageTitle } from '../components/ui'

type Summary = Record<string, unknown>
const share = (s: Summary, k: string) => s[k] as Share | undefined
const frac = (x?: Share) => (x && x.n ? `${x.hits}/${x.n}` : '–')
const pct = (x?: Share) => (x && x.n ? `${(Math.round((x.hits / x.n) * 1000) / 10)} %` : '')

const ROWS: { label: string; help: string; value: (s: Summary) => [string, string?] }[] = [
  { label: 'Severity right', help: 'cases that should be drafted',
    value: (s) => [frac(share(s, 'severity_accuracy')), pct(share(s, 'severity_accuracy'))] },
  { label: 'Root cause (6M) right', help: 'cases that should be drafted',
    value: (s) => [frac(share(s, 'root_cause_accuracy')), pct(share(s, 'root_cause_accuracy'))] },
  { label: 'Refused when it should', help: 'cases built to be refused (missing facts, out of scope…)',
    value: (s) => [frac(share(s, 'abstention_correct'))] },
  { label: 'Refused a good case', help: 'cases that should be drafted, but the AI refused',
    value: (s) => [frac(share(s, 'false_abstentions'))] },
  { label: 'Runs with no valid draft', help: 'no valid draft within the step budget',
    value: (s) => [s.failed_runs ? `${(s.failed_runs as string[]).length}/${s.cases}` : '–'] },
  { label: 'Required documents cited', help: 'recall: cited the SOPs it should',
    value: (s) => [(s.required_doc_recall as number | undefined)?.toFixed(2) ?? '–'] },
  { label: 'Similar past deviations found', help: 'recall, over the cases that list one',
    value: (s) => [(s.similar_recall as number | undefined)?.toFixed(2) ?? '–'] },
  { label: 'Quotes found in the cited passage', help: 'checked by code (v4.5 and later)',
    value: (s) => [frac(share(s, 'quotes_verified')), pct(share(s, 'quotes_verified'))] },
  { label: 'Citations that support their claim', help: 'judged by a second model; – = not judged yet', value: (s) => {
    const c = s.citation_support as { supported: number; n: number; rate: number } | undefined
    return c ? [`${c.supported}/${c.n}`, pct({ hits: c.supported, n: c.n, rate: c.rate })] : ['–'] } },
  { label: 'Judge vs spot-check sheet', help: '20 pairs, labelled by a second model', value: (s) => {
    const sc = s.spot_check as { agree: number; n: number } | null
    return sc ? [`${sc.agree}/${sc.n} agree`] : ['–'] } },
  { label: 'Median time per case', help: 'laptop GPU',
    value: (s) => [s.latency_s_median != null ? `${Math.round(s.latency_s_median as number)} s` : '–'] },
]

const NOTES: Record<string, string> = {
  investigation_v1: 'Baseline: search tools and a schema.',
  investigation_v2: 'Tells the model its step budget; read a section before citing it.',
  investigation_v3: 'Core severity and 6M rules given up front, rule ID required, 2 worked examples.',
  investigation_v4_4: 'Reads the matching SOP sections and the 3 closest past deviations first; asks "may I draft this?".',
  investigation_v4_5: 'v4.4 plus a short quote under each citation, checked by code.',
}

const CURRENT = 'investigation_v4_5'
const SAME_RULES = ['ollama-investigation_v3-rules32', 'ollama-investigation_v4_4']
const FRESH = ['heldout/ollama-investigation_v4_4', 'heldout/ollama-investigation_v4_5']
const OLDER = ['ollama-investigation_v1', 'ollama-investigation_v2', 'ollama-investigation_v3']

const label = (v: string) => v.replace('investigation_', '').replace('_', '.')

function RunTable({ title, badge, runs }: { title: string; badge: string; runs: EvalRun[] }) {
  // a metric no run in this table has (e.g. quotes before v4.5) is left out
  const rows = ROWS.filter((row) => runs.some((r) => row.value(r.summary)[0] !== '–'))
  return (
    <Card title={title} right={<Badge>{badge}</Badge>} flush>
      <table className="data-table">
        <thead>
          <tr>
            <th className="align-bottom">Metric</th>
            {runs.map((r) => {
              const current = r.run.prompt_version === CURRENT
              return (
                <th key={r.folder} className={`text-right normal-case tracking-normal whitespace-normal ${current ? 'bg-blue-50' : ''}`}>
                  <div className="text-sm font-semibold text-slate-800">{current && <Badge color="blue">current</Badge>} Prompt {label(r.run.prompt_version)}</div>
                  <div className="text-[11px] font-normal text-slate-500 max-w-48 ml-auto">{NOTES[r.run.prompt_version]}</div>
                </th>
              )
            })}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.label}>
              <td>
                <div className="font-medium">{row.label}</div>
                <div className="text-xs text-slate-500">{row.help}</div>
              </td>
              {runs.map((r) => {
                const [main, sub] = row.value(r.summary)
                return (
                  <td key={r.folder} className={`text-right align-middle tabular-nums ${r.run.prompt_version === CURRENT ? 'bg-blue-50 font-semibold' : ''}`}>
                    {main}{sub && <span className="ml-1 text-xs font-normal text-slate-500">({sub})</span>}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  )
}

export default function Results() {
  const [runs, setRuns] = useState<EvalRun[] | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { api.evalResults().then(setRuns).catch((e) => setError(e.message)) }, [])

  const pick = (folders: string[]) =>
    folders.map((f) => runs?.find((r) => r.folder === f)).filter((r): r is EvalRun => !!r)
  const model = runs?.[0]?.run.model

  return (
    <div className="space-y-5">
      <PageTitle title="Evaluation results"
        sub={`Held-out cases the AI never saw during development, labels written before any run. Local model${model ? ` ${model}` : ''} (Ollama, thinking on) on a laptop GPU.`} />
      <ErrorBox>{error}</ErrorBox>
      {!runs ? <p className="text-sm text-slate-500">Loading…</p> : (<>
        <RunTable title="30 eval cases, same rules (SOP-002 version 3.2): v3 vs v4.4"
          badge="one case ≈ 4 points (1 of 24): small gaps are noise" runs={pick(SAME_RULES)} />
        <RunTable title="10 fresh cases written after tuning ended: v4.4 vs v4.5"
          badge="10 cases are few: direction only (similar deviations: 1 case)" runs={pick(FRESH)} />
        <RunTable title="Earlier versions on the 30 eval cases (older rules, SOP-002 version 3.1)"
          badge="not comparable with the tables above" runs={pick(OLDER)} />
      </>)}
      <Card title="How to read this">
        <ul className="text-sm space-y-2 list-disc pl-5">
          <li>v4.5 is the current version. It has been run on the 10 fresh cases, not yet on the 30 eval cases.</li>
          <li>Prompts were tuned on demo and practice deviations, never on these cases, and every run is reported.</li>
          <li>The local model is not fully repeatable: two identical runs differ on about 7 of 24 answers, so gaps of 1 or 2 cases are noise. The gains in severity and in finding the right documents and past cases are well beyond that.</li>
          <li>A ✓ quote proves the sentence is really in the cited passage, not that it proves the claim. Citation support is judged by a second model (<code className="text-xs">gpt-oss-20b</code>); v4.4 and v4.5 are not judged yet.</li>
          <li>The drafts are still wrong often enough that a qualified person checks every one, with the cited passages next to the draft.</li>
        </ul>
      </Card>
    </div>
  )
}
