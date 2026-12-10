// Types and calls for the FastAPI backend (backend/api.py). Field names match the API.

export type Severity = 'minor' | 'major' | 'critical'
export type SixM = 'Man' | 'Machine' | 'Method' | 'Material' | 'Measurement' | 'Environment'
export const SIX_M: SixM[] = ['Man', 'Machine', 'Method', 'Material', 'Measurement', 'Environment']
export const SEVERITIES: Severity[] = ['minor', 'major', 'critical']

// v4.5: the sentence each citation relies on (older drafts have none)
export interface Evidence { citation: string; quote: string }
// v4.5: per 'citation|quote', whether code found the quote in the cited passage
export type QuoteChecks = Record<string, { verified: boolean; hint: string }>
export interface Claim { text: string; citations: string[]; evidence?: Evidence[] }
export interface Capa { type: 'corrective' | 'preventive'; action: string; citations: string[]; evidence?: Evidence[] }

export interface InvestigationDraft {
  insufficient_evidence: boolean
  missing_information: string[]
  severity: Severity | null
  severity_justification: Claim | null
  root_cause_category: SixM | null
  root_cause_hypothesis: Claim | null
  similar_past_deviations: string[]
  proposed_capa: Capa[]
  confidence: 'low' | 'medium' | 'high'
}

export type Status = 'new' | 'drafting' | 'draft_ready' | 'draft_failed' | 'approved' | 'rejected'

export interface Deviation {
  id: string
  date: string
  area: string
  product: string
  batch: string
  reporter: string
  description: string
  immediate_actions: string
  status: Status
  created_at: string
}

export interface DeviationRow extends Deviation {
  ai_severity: Severity | null
  ai_root_cause: SixM | null
  ai_abstained: boolean | null
  decision: Action | null
  reviewer: string | null
}

export interface RunMeta {
  provider?: string
  model?: string
  prompt_version?: string
  retrieved?: string[]
  steps?: number
  latency_s?: number
  prompt_tokens?: number
  completion_tokens?: number
  error?: string | null
}

export interface DraftRecord {
  id: number
  created_at: string
  error: string | null
  draft: InvestigationDraft | null
  run: RunMeta
}

export type Action = 'approve' | 'edit_approve' | 'reject'

export interface Decision {
  id: number
  draft_id: number
  reviewer: string
  action: Action
  reason: string | null
  final: InvestigationDraft | null
  created_at: string
  corrects_id: number | null
  changed_fields?: string[]
  history?: Decision[]
}

export interface PassageRef { id: string; title: string; heading: string }

export interface Passage { title: string; heading: string; version: string; text: string }

export interface AuditEntry {
  seq: number
  ts: string
  actor: string
  event: string
  deviation_id: string | null
  payload: Record<string, unknown>
  prev_hash: string
  hash: string
}

export interface DeviationDetail {
  deviation: Deviation
  draft: DraftRecord | null
  decision: Decision | null
  passages: Record<string, Passage>
  quote_checks?: QuoteChecks
  audit: AuditEntry[]
}

export interface VerifyResult {
  ok: boolean
  checked: number
  broken_seq: number | null
  problem: string | null
}

export interface Share { hits: number; n: number; rate: number }
export interface EvalRun {
  folder: string
  run: { provider: string; model: string; prompt_version: string }
  scored_on: string
  summary: Record<string, unknown>
}

export class ApiError extends Error {}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(path, {
      ...init,
      headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
    })
  } catch {
    throw new ApiError('The API is not reachable. Is the backend running on port 8000?')
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    const detail = body?.detail
    const message = typeof detail === 'string'
      ? detail
      : Array.isArray(detail)
        ? detail.map((d: { loc?: string[]; msg: string }) =>
            `${d.loc?.slice(1).join('.') || 'input'}: ${d.msg}`).join('; ')
        : `${res.status} ${res.statusText}`
    throw new ApiError(message)
  }
  return res.json() as Promise<T>
}

export const api = {
  listDeviations: () => call<DeviationRow[]>('/api/deviations'),
  getDeviation: (id: string) => call<DeviationDetail>(`/api/deviations/${id}`),
  createDeviation: (body: Omit<Deviation, 'id' | 'status' | 'created_at'>) =>
    call<Deviation>('/api/deviations', { method: 'POST', body: JSON.stringify(body) }),
  investigate: (id: string) =>
    call<{ id: string; status: Status }>(`/api/deviations/${id}/investigate`, { method: 'POST' }),
  decide: (id: string, body: { reviewer: string; action: Action; reason: string;
    final?: InvestigationDraft; corrects?: number }) =>
    call<Decision>(`/api/deviations/${id}/decision`, { method: 'POST', body: JSON.stringify(body) }),
  passageIndex: () => call<PassageRef[]>('/api/passages'),
  audit: () => call<AuditEntry[]>('/api/audit'),
  verify: () => call<VerifyResult>('/api/audit/verify'),
  evalResults: () => call<EvalRun[]>('/api/eval/results'),
}

/** ISO time from the API (UTC) shown in the browser's local time. */
export function localTime(iso: string) {
  return new Date(iso).toLocaleString('en-GB', { // fixed English format, whatever the browser language
    year: 'numeric', month: 'short', day: '2-digit', hour: '2-digit', minute: '2-digit',
  })
}
