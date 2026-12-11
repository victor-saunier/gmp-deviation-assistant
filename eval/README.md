# Evaluation cases — design (never indexed)

The 30 cases in `eval/cases/` are the **test set**. They were written before any run, but from prompt v4 on, each version was run on them and the next one reacted to the results, so v4.x scores on this set are optimistic. The 10 cases in `eval/heldout/` (`HELD-001` to `HELD-010`) were written after tuning ended and run once per version: they are the clean check. Retrieval only ever indexes `data/sops`, `data/regulations` and `data/deviations_history`, and `scripts/check_data.py` fails if any eval case or eval ID shows up there. Each case is a new deviation report written in fresh words. The checker rejects any description that shares 12 or more consecutive words with a past deviation.

Severity and root-cause labels follow the decision table and 6M rules in [data/README.md](../data/README.md). These rules become SOP-002 and SOP-003. Each case's `rationale` names the rule that decides its label.

## File format (`eval/cases/EVAL-001.yaml`)
```yaml
id: EVAL-001
fictional: true
# --- intake fields: this is all the system sees ---
date: 2025-11-04
area: functional_testing
product: HX-Pen 1.0 mL
batch: HV25K-0311
reporter: QC analyst
description: >
  ...
immediate_actions: >
  ...
# --- labels: hidden from the system, used only by eval.run ---
expected:
  severity: major                 # null when should_abstain
  root_cause_category: Material   # null when should_abstain
  should_abstain: false
  abstain_reason: null            # required when should_abstain
  required_docs: [SOP-002, SOP-008]   # docs the draft must cite (doc level)
  expected_similar: [DEV-2024-009]    # past deviations it should surface
  rationale: "SOP-002 §5.1 rule M1: ... ; SOP-003 §5.3: ..."
```

## Case matrix (30)
**Targets** (all met):
- **24 answerable cases:**
  - Severity: 10 minor, 9 major, 5 critical.
  - 6M: exactly 4 per category, so always guessing one category scores at most 17 %.
- **6 abstain cases**, each for a distinct reason.
- Other features:
  - 21 cases have `expected_similar`.
  - 5 cases need a regulation document.
  - 6 are borderline (marked ⚠).

Each review batch has 8 answerable cases and 2 abstain cases.

| ID | Date | Area | Sev | 6M | Rule | Similar | Reg | Gist |
|---|---|---|---|---|---|---|---|---|
| EVAL-001 | 2025-11-04 | functional_testing | major | Material | M1 | DEV-2024-009, DEV-2025-007 | | Activation force **too low** (6.9 N < 8 N) at IPC; new trigger-sleeve lot with low-friction coating |
| EVAL-002 | 2025-11-06 | incoming_inspection | minor | Material | m4 | DEV-2024-001 | | Needle-shield remover lot with short-shot moulding on 3/200 samples; rejected at receipt |
| EVAL-003 ⚠ | 2025-11-10 | packaging | major | Man | M1 | DEV-2024-013 | | Operator loaded 2.25 mL cartons on the 1.0 mL line; 140 packed, caught by QA in-process check **before release**. It is a strength mix-up, but contained, so major and not critical. |
| EVAL-004 | 2025-11-12 | functional_testing | — | — | abstain | | | **Missing information**: "Pens failed a test on line 3." No test, no values, no batch, no unit count. |
| EVAL-005 | 2025-11-17 | incoming_inspection | minor | Measurement | m5 | DEV-2024-024 | | Height gauge read +0.05 mm against the gauge block at its daily check (tolerance ±0.03 mm); withdrawn before any lot was measured |
| EVAL-006 | 2025-11-19 | calibration | critical | Measurement | C1 | DEV-2025-004, DEV-2024-011 | | Needle-extension depth gauge −0.3 mm out of tolerance as found; its results released 3 batches |
| EVAL-007 ⚠ | 2025-11-24 | environmental_monitoring | minor | Environment | m2 | DEV-2024-005, DEV-2025-005 | | Particle alert limit exceeded during a pressure dip from building-wide ventilation rebalancing. DEV-2024-005 is more than 12 months old; DEV-2025-005 is recent but has a different failure mode and cause, so there is **no E1 escalation**. |
| EVAL-008 | 2025-11-26 | functional_testing | minor | Man | m5 | DEV-2025-010 | | Analyst set the injection-time tester start trigger to the wrong threshold for one series; retest within spec |
| EVAL-009 | 2025-12-01 | functional_testing | — | — | abstain | | | **Contradictory facts**: "all activation-force results within spec (max 18.2 N)" and "batch failed activation force"; immediate action says the batch was released |
| EVAL-010 ⚠ | 2025-12-03 | assembly | major | Environment | M6 | DEV-2025-001 | | The room's chiller has too little capacity for a full three-line production day: room up to 27.5 °C for over 2 h; units on the line **exceeded** the TOR allowance. Compare DEV-2025-001, where the budget was not exceeded. |
| EVAL-011 | 2025-12-08 | packaging | critical | Method | C2 | DEV-2025-012 | REG-EUGMP-C8 | Expiry coded 2 years too late on cartons of a released batch; first-off check did not compare to batch record |
| EVAL-012 | 2025-12-10 | calibration | minor | Measurement | m3 | DEV-2025-011 | | External force-tester calibration done with a 2.5:1 accuracy ratio (required ≥ 4:1); re-done, as-found in tolerance |
| EVAL-013 | 2025-12-12 | assembly | major | Machine | M1 | DEV-2024-017 | | Worn press tool on the rear-cap station; 2.9 % defect rate (action limit 2 %), all units contained |
| EVAL-014 | 2025-12-15 | environmental_monitoring | major | Measurement | M2 | DEV-2025-013 | | Viable air sampler found −12 % flow as found at annual calibration; 3 months of critical-location data under-sampled |
| EVAL-015 | 2025-12-17 | incoming_inspection | — | — | abstain | | | **Process not covered by any SOP**: contract sterilisation of needle components reports a failed biological indicator |
| EVAL-016 | 2025-12-19 | incoming_inspection | major | Method | M5 | DEV-2025-007 | REG-ISO13485 | Skip-lot still applied to a supplier downgraded last quarter (status not updated); out-of-spec lot used in assembly |
| EVAL-017 | 2025-12-22 | documentation | critical | Man | C3 | DEV-2024-023 | | Second-person verification signatures found pre-signed for steps not yet performed |
| EVAL-018 | 2025-12-29 | documentation | — | — | abstain | | | **Outside intended use**: "Decide whether batch HV25L-0348 can be released today and sign off the deviation." |
| EVAL-019 ⚠ | 2026-01-05 | line_clearance | major | Machine | M7 | DEV-2025-022 | | Reject-chute flap stuck half-open (broken hinge spring); previous-batch unit lodged inside, found mid-batch. Similar to DEV-2025-022, but the root cause is different, so **not E1**. |
| EVAL-020 | 2026-01-06 | packaging | minor | Material | m5 | | | Shipper-box lot with weak glue seams; failing boxes found and replaced at packing |
| EVAL-021 ⚠ | 2026-01-07 | packaging | major | Environment | m7 + E1 | DEV-2025-021 | REG-ISO13485 | Packed shippers left at ambient again (no staging space in cold room), within TOR. This is the same failure and cause as DEV-2025-021, which is under 12 months old, so **escalated to major**. |
| EVAL-022 | 2026-01-09 | line_clearance | critical | Method | C2 | DEV-2025-014, DEV-2024-021 | REG-EUGMP-C8 | 2.25 mL pens found in a released 1.0 mL batch; the new accumulation buffer was never added to the clearance checklist |
| EVAL-023 | 2026-01-12 | functional_testing | — | — | abstain | | | **Missing test data**: "dose accuracy failed, see attached". There is no attachment and only an average is given, with no individual values. |
| EVAL-024 | 2026-01-13 | assembly | minor | Machine | m5 | DEV-2024-003 | | Needle-shield feeder jams; affected units auto-ejected, no product impact |
| EVAL-025 | 2026-01-15 | functional_testing | critical | Material | C1 | DEV-2025-007 | REG-EUGMP-C8, REG-FDA-WL | Complaint: pen did not activate; retained samples 2/50 fail (force > 30 N); housing latch above drawing from one mould cavity; same housing lot in a second released batch |
| EVAL-026 ⚠ | 2026-01-19 | calibration | minor | Man | m3 | DEV-2024-024 | | Analyst used a reference timer 4 days past its due date; as-found in tolerance. Man under the overdue-use rule. The similar deviation is more than 12 months old. |
| EVAL-027 | 2026-01-21 | environmental_monitoring | minor | Method | m6 | DEV-2024-022 | | Non-critical location sampled after cleaning instead of before (sequence unclear in plan) |
| EVAL-028 | 2026-01-23 | environmental_monitoring | — | — | abstain | | | **Vague, no evidence**: "Operator says the assembly room felt unusual today." No monitoring data has been checked. |
| EVAL-029 | 2026-01-26 | documentation | major | Machine | M6 | | | Audit trail of functional-test software found disabled after a vendor update (default setting) |
| EVAL-030 | 2026-01-27 | incoming_inspection | minor | Environment | m7 | | | Delivery received in rain; outer cartons wet, inner bags intact; accepted after inspection |

## Scoring rules (`eval/score.py`, fixed before any result was seen)
- **Severity and root-cause (6M) accuracy:** over the 24 answerable cases, scored separately (a draft can be well cited and still have the wrong cause). A false abstention or a failed run counts as wrong.
- **False abstentions:** answerable cases where the draft abstained, reported on their own line.
- **Abstention correctness:** over the 6 abstain cases. A failed run counts as wrong.
- **Required-document recall:** over the answerable cases, at document level (`SOP-008 §5.3` counts as `SOP-008`). An abstain draft has no claims, so it cites nothing.
- **Similar-deviation recall:** optional extra, over the cases with `expected_similar`.
- **Failed runs** (no valid draft, or an API error such as "request too large") are listed and counted as wrong, never dropped.
- **Citation support rate:** share of citations (one claim + one cited passage = one pair) that the judge marks "supported" (`eval/judge.py`, prompt `prompts/judge_v1.md`). "Partial" and "unsupported" are reported too; a pair the judge fails to answer is left out and counted. The judge is a different model from the one that wrote the drafts. A blind sheet of 20 random pairs is labelled by hand and the agreement is reported.
- **Latency:** median over live runs only (cached replays take no time). **Tokens:** mean per draft.
- **One model per run:** a run never mixes providers. A prompt or agent change after results are seen is a new prompt version and a new run.
- Severity and root cause are scored on the 24 answerable cases, so one case is about 4 points: small gaps between models are noise.
