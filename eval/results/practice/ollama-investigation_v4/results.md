# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4`

| Metric | Result |
|---|---|
| Severity accuracy | 7/7 (100%) |
| Root-cause (6M) accuracy | 6/7 (86%) |
| Abstention correct (should abstain) | 1/1 (100%) |
| False abstentions (answerable) | 0/7 (0%) |
| Required-document recall | 0.869 |
| Similar-deviation recall (extra) | None |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 84.3 |
| Mean tokens per draft (prompt / completion) | 14479.625 / 1657 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

8 cases. Severity and root cause are scored on 7 answerable cases: one case moves them by 14.3 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| PRACTICE-001 | minor / Man | minor / Man | ✓ | ✓ | 67% | 3 |  |
| PRACTICE-002 | major / Machine | major / Machine | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-003 | minor / Material | minor / Material | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-004 | critical / Measurement | critical / Measurement | ✓ | ✓ | 75% | 2 |  |
| PRACTICE-005 | major / Environment | major / Machine | ✓ | ✗ | 100% | 2 |  |
| PRACTICE-006 | minor / Man | minor / Man | ✓ | ✓ | 100% | 4 |  |
| PRACTICE-007 | major / Method | major / Method | ✓ | ✓ | 67% | 2 |  |
| PRACTICE-008 | abstain | abstain | ✓ |  |  | 2 |  |
