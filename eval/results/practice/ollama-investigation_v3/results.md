# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v3`

| Metric | Result |
|---|---|
| Severity accuracy | 6/7 (86%) |
| Root-cause (6M) accuracy | 6/7 (86%) |
| Abstention correct (should abstain) | 1/1 (100%) |
| False abstentions (answerable) | 0/7 (0%) |
| Required-document recall | 0.643 |
| Similar-deviation recall (extra) | None |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 57.6 |
| Mean tokens per draft (prompt / completion) | 13665.75 / 2429 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

8 cases. Severity and root cause are scored on 7 answerable cases: one case moves them by 14.3 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| PRACTICE-001 | minor / Man | minor / Man | ✓ | ✓ | 67% | 2 |  |
| PRACTICE-002 | major / Machine | minor / Machine | ✗ | ✓ | 67% | 3 |  |
| PRACTICE-003 | minor / Material | minor / Material | ✓ | ✓ | 67% | 3 |  |
| PRACTICE-004 | critical / Measurement | critical / Measurement | ✓ | ✓ | 50% | 5 |  |
| PRACTICE-005 | major / Environment | major / Machine | ✓ | ✗ | 67% | 5 |  |
| PRACTICE-006 | minor / Man | minor / Man | ✓ | ✓ | 67% | 3 |  |
| PRACTICE-007 | major / Method | major / Method | ✓ | ✓ | 67% | 1 |  |
| PRACTICE-008 | abstain | abstain | ✓ |  |  | 3 |  |
