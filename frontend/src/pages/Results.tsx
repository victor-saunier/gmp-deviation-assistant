import { useEffect, useState } from 'react'
import { api, type EvalRun, type Share } from '../api'
import { Badge, Card, ErrorBox, PageTitle } from '../components/ui'

type Summary = Record<string, unknown>
const share = (s: Summary, k: string) => s[k] as Share | undefined
const frac = (x?: Share) => (x && x.n ? `${x.hits}/${x.n}` : '–')
const pct = (x?: Share) => (x && x.n ? `${(Math.round((x.hits / x.n) * 1000) / 10)} %` : '')

const ROWS: { label: string; help: string; value: (s: Summary) => [string, string?] }[] = [
  { label: 'Severity accuracy', help: '24 answerable cases',
    value: (s) => [frac(share(s, 'severity_accuracy')), pct(share(s, 'severity_accuracy'))] },
  { label: 'Root-cause (6M) accuracy', help: '24 answerable cases',
    value: (s) => [frac(share(s, 'root_cause_accuracy')), pct(share(s, 'root_cause_accuracy'))] },
  { label: 'Abstention correct', help: '6 cases built to be unanswerable',
    value: (s) => [frac(share(s, 'abstention_correct'))] },
  { label: 'False abstentions', help: 'answerable cases where the AI refused',
    value: (s) => [frac(share(s, 'false_abstentions'))] },
  { label: 'Failed runs', help: 'no valid draft within 8 steps',
    value: (s) => [`${(s.failed_runs as string[] | undefined)?.length ?? '–'}/${s.cases ?? 30}`] },
  { label: 'Required-document recall', help: 'cited the SOPs it should',
    value: (s) => [(s.required_doc_recall as number | undefined)?.toFixed(2) ?? '–'] },
  { label: 'Similar past deviations found', help: 'recall',
    value: (s) => [(s.similar_recall as number | undefined)?.toFixed(2) ?? '–'] },
  { label: 'Citation support rate', help: 'citation really supports the claim (LLM judge)', value: (s) => {
    const c = s.citation_support as { supported: number; n: number; rate: number } | undefined
    return c ? [`${c.supported}/${c.n}`, `${Math.round(c.rate * 100)} %`] : ['–'] } },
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
}

export default function Results() {
  const [runs, setRuns] = useState<EvalRun[] | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { api.evalResults().then(setRuns).catch((e) => setError(e.message)) }, [])

  const local = (runs ?? []).filter((r) => r.run.provider === 'ollama')
    .sort((a, b) => a.run.prompt_version.localeCompare(b.run.prompt_version))
  const best = local.at(-1)?.run.prompt_version

  return (
    <div className="space-y-5">
      <PageTitle title="Evaluation results"
        sub="30 held-out cases the AI never saw during development (24 answerable, 6 built to be unanswerable). Labels written before any run." />
      <ErrorBox>{error}</ErrorBox>
      <Card title={local[0] ? `Local model: ${local[0].run.model} (Ollama, thinking on)` : 'Local model'}
        right={<Badge>one case ≈ 3 points: small gaps are noise</Badge>}>
        {!runs ? <p className="text-sm text-slate-500">Loading…</p> : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left border-b border-slate-200">
                <th className="py-2 pr-4 text-xs uppercase tracking-wide text-slate-500">Metric</th>
                {local.map((r) => (
                  <th key={r.folder} className={`py-2 px-3 text-right ${r.run.prompt_version === best ? 'bg-blue-50' : ''}`}>
                    <div className="font-semibold">Prompt {r.run.prompt_version.replace('investigation_', '')}</div>
                    <div className="text-[11px] font-normal text-slate-500 max-w-48 ml-auto">{NOTES[r.run.prompt_version]}</div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {ROWS.map((row) => (
                <tr key={row.label} className="border-b border-slate-100">
                  <td className="py-2 pr-4">
                    <div className="font-medium">{row.label}</div>
                    <div className="text-xs text-slate-500">{row.help}</div>
                  </td>
                  {local.map((r) => {
                    const [main, sub] = row.value(r.summary)
                    return (
                      <td key={r.folder} className={`py-2 px-3 text-right tabular-nums ${r.run.prompt_version === best ? 'bg-blue-50 font-semibold' : ''}`}>
                        {main}{sub && <span className="ml-1 text-xs font-normal text-slate-500">({sub})</span>}
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      <Card title="How to read this">
        <ul className="text-sm space-y-2 list-disc pl-5">
          <li>Each prompt version was chosen on 3 demo and 8 practice deviations, never on these 30 cases, and every version was run once and is reported.</li>
          <li>v3 fixed most root-cause errors and every failed run. Most remaining severity errors are one level too low (major rated minor).</li>
          <li>Many citations still do not support the claim they are attached to, and v3 rarely searches past deviations. That is why the AI only drafts and a qualified person decides, with the cited passages next to the draft.</li>
          <li>Citation support is judged by a second model (<code className="text-xs">gpt-oss-20b</code>); its spot-check was also labelled by a model, not a person. A human-labelled sheet and a free cloud model comparison are next.</li>
        </ul>
      </Card>
    </div>
  )
}
