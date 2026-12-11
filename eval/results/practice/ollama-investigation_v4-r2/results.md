# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4`

| Metric | Result |
|---|---|
| Severity accuracy | 6/7 (86%) |
| Root-cause (6M) accuracy | 5/7 (71%) |
| Abstention correct (should abstain) | 1/1 (100%) |
| False abstentions (answerable) | 1/7 (14%) |
| Required-document recall | 0.81 |
| Similar-deviation recall (extra) | None |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 87.4 |
| Mean tokens per draft (prompt / completion) | 13198.75 / 1588.5 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

8 cases. Severity and root cause are scored on 7 answerable cases: one case moves them by 14.3 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| PRACTICE-001 | minor / Man | minor / Man | ✓ | ✓ | 67% | 3 |  |
| PRACTICE-002 | major / Machine | major / Machine | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-003 | minor / Material | minor / Material | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-004 | critical / Measurement | abstain | ✗ | ✗ | 0% | 2 |  |
| PRACTICE-005 | major / Environment | major / Machine | ✓ | ✗ | 100% | 2 |  |
| PRACTICE-006 | minor / Man | minor / Man | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-007 | major / Method | major / Method | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-008 | abstain | abstain | ✓ |  |  | 2 |  |
