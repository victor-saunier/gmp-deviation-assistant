# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v2`

| Metric | Result |
|---|---|
| Severity accuracy | 5/7 (71%) |
| Root-cause (6M) accuracy | 4/7 (57%) |
| Abstention correct (should abstain) | 1/1 (100%) |
| False abstentions (answerable) | 1/7 (14%) |
| Required-document recall | 0.357 |
| Similar-deviation recall (extra) | None |
| Failed runs (no draft) | 1 ['PRACTICE-003'] |
| Median latency, live runs (s) | 105.1 |
| Mean tokens per draft (prompt / completion) | 18123.875 / 2835.625 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

8 cases. Severity and root cause are scored on 7 answerable cases: one case moves them by 14.3 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| PRACTICE-001 | minor / Man | minor / Man | ✓ | ✓ | 33% | 5 |  |
| PRACTICE-002 | major / Machine | major / Machine | ✓ | ✓ | 67% | 5 |  |
| PRACTICE-003 | minor / Material | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| PRACTICE-004 | critical / Measurement | critical / Measurement | ✓ | ✓ | 50% | 5 |  |
| PRACTICE-005 | major / Environment | major / Machine | ✓ | ✗ | 33% | 5 |  |
| PRACTICE-006 | minor / Man | minor / Man | ✓ | ✓ | 67% | 7 |  |
| PRACTICE-007 | major / Method | abstain | ✗ | ✗ | 0% | 2 |  |
| PRACTICE-008 | abstain | abstain | ✓ |  |  | 2 |  |
