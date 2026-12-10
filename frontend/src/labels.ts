// Display labels and small helpers shared by several pages.
import type { Action } from './api'

export const actionLabel: Record<Action, string> = {
  approve: 'Approved',
  edit_approve: 'Edited then approved',
  reject: 'Rejected',
}

export const EVENT_LABELS: Record<string, string> = {
  deviation_created: 'Deviation recorded',
  ai_draft_started: 'AI draft started',
  ai_draft_created: 'AI draft created',
  ai_draft_failed: 'AI draft failed',
  review_decision: 'Reviewer decision',
  decision_corrected: 'Decision corrected',
}

/** Rule IDs (SOP-002 §5.1/§5.2, e.g. M3, C2, m5, E1) named in a piece of text. */
export function ruleIds(...texts: (string | undefined)[]): Set<string> {
  const ids = new Set<string>()
  for (const t of texts) for (const m of (t ?? '').matchAll(/\b(C[1-4]|M[1-7]|m[1-7]|E[12])\b/g)) ids.add(m[1])
  return ids
}
