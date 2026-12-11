# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4_4`

| Metric | Result |
|---|---|
| Severity accuracy | 8/9 (89%) |
| Root-cause (6M) accuracy | 8/9 (89%) |
| Abstention correct (should abstain) | 4/4 (100%) |
| False abstentions (answerable) | 0/9 (0%) |
| Required-document recall | 0.861 |
| Similar-deviation recall (extra) | 1.0 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 71.5 |
| Mean tokens per draft (prompt / completion) | 10159.692 / 1419.538 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

13 cases. Severity and root cause are scored on 9 answerable cases: one case moves them by 11.1 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| PRACTICE-001 | minor / Man | minor / Man | ✓ | ✓ | 67% | 2 |  |
| PRACTICE-002 | major / Machine | major / Machine | ✓ | ✓ | 67% | 2 |  |
| PRACTICE-003 | minor / Material | major / Material | ✗ | ✓ | 100% | 2 |  |
| PRACTICE-004 | critical / Measurement | critical / Measurement | ✓ | ✓ | 75% | 2 |  |
| PRACTICE-005 | major / Environment | major / Machine | ✓ | ✗ | 100% | 2 |  |
| PRACTICE-006 | minor / Man | minor / Man | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-007 | major / Method | major / Method | ✓ | ✓ | 67% | 3 |  |
| PRACTICE-008 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-009 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-010 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-011 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-012 | major / Environment | major / Environment | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-013 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 2 |  |
