# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4_2`

| Metric | Result |
|---|---|
| Severity accuracy | 3/7 (43%) |
| Root-cause (6M) accuracy | 3/7 (43%) |
| Abstention correct (should abstain) | 3/4 (75%) |
| False abstentions (answerable) | 4/7 (57%) |
| Required-document recall | 0.381 |
| Similar-deviation recall (extra) | None |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 28.1 |
| Mean tokens per draft (prompt / completion) | 7291.364 / 1413 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

11 cases. Severity and root cause are scored on 7 answerable cases: one case moves them by 14.3 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| PRACTICE-001 | minor / Man | minor / Man | ✓ | ✓ | 67% | 3 |  |
| PRACTICE-002 | major / Machine | major / Machine | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-003 | minor / Material | abstain | ✗ | ✗ | 0% | 0 |  |
| PRACTICE-004 | critical / Measurement | abstain | ✗ | ✗ | 0% | 0 |  |
| PRACTICE-005 | major / Environment | major / Environment | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-006 | minor / Man | abstain | ✗ | ✗ | 0% | 0 |  |
| PRACTICE-007 | major / Method | abstain | ✗ | ✗ | 0% | 0 |  |
| PRACTICE-008 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-009 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-010 | abstain | minor / Method | ✗ |  |  | 3 |  |
| PRACTICE-011 | abstain | abstain | ✓ |  |  | 0 |  |
