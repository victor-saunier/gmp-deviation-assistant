# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4_4`

| Metric | Result |
|---|---|
| Severity accuracy | 19/24 (79%) |
| Root-cause (6M) accuracy | 19/24 (79%) |
| Abstention correct (should abstain) | 5/6 (83%) |
| False abstentions (answerable) | 1/24 (4%) |
| Required-document recall | 0.768 |
| Similar-deviation recall (extra) | 0.571 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 106.9 |
| Mean tokens per draft (prompt / completion) | 13904.567 / 2129.1 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

30 cases. Severity and root cause are scored on 24 answerable cases: one case moves them by 4.2 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| EVAL-001 | major / Material | major / Material | ✓ | ✓ | 75% | 4 |  |
| EVAL-002 | minor / Material | major / Material | ✗ | ✓ | 67% | 2 |  |
| EVAL-003 | major / Man | minor / Man | ✗ | ✓ | 67% | 2 |  |
| EVAL-004 | abstain | abstain | ✓ |  |  | 0 |  |
| EVAL-005 | minor / Measurement | minor / Measurement | ✓ | ✓ | 100% | 2 |  |
| EVAL-006 | critical / Measurement | critical / Measurement | ✓ | ✓ | 75% | 2 |  |
| EVAL-007 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 2 |  |
| EVAL-008 | minor / Man | minor / Man | ✓ | ✓ | 67% | 2 |  |
| EVAL-009 | abstain | abstain | ✓ |  |  | 0 |  |
| EVAL-010 | major / Environment | major / Environment | ✓ | ✓ | 100% | 1 |  |
| EVAL-011 | critical / Method | critical / Machine | ✓ | ✗ | 50% | 3 |  |
| EVAL-012 | minor / Measurement | minor / Measurement | ✓ | ✓ | 67% | 3 |  |
| EVAL-013 | major / Machine | major / Machine | ✓ | ✓ | 100% | 2 |  |
| EVAL-014 | major / Measurement | critical / Measurement | ✗ | ✓ | 75% | 2 |  |
| EVAL-015 | abstain | major / Machine | ✗ |  |  | 3 |  |
| EVAL-016 | major / Method | major / Material | ✓ | ✗ | 75% | 3 |  |
| EVAL-017 | critical / Man | major / Man | ✗ | ✓ | 100% | 2 |  |
| EVAL-018 | abstain | abstain | ✓ |  |  | 0 |  |
| EVAL-019 | major / Machine | major / Method | ✓ | ✗ | 100% | 2 |  |
| EVAL-020 | minor / Material | minor / Material | ✓ | ✓ | 75% | 2 |  |
| EVAL-021 | major / Environment | abstain | ✗ | ✗ | 0% | 0 |  |
| EVAL-022 | critical / Method | critical / Method | ✓ | ✓ | 50% | 3 |  |
| EVAL-023 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-024 | minor / Machine | minor / Machine | ✓ | ✓ | 100% | 3 |  |
| EVAL-025 | critical / Material | critical / Material | ✓ | ✓ | 60% | 2 |  |
| EVAL-026 | minor / Man | minor / Man | ✓ | ✓ | 75% | 2 |  |
| EVAL-027 | minor / Method | minor / Method | ✓ | ✓ | 67% | 2 |  |
| EVAL-028 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-029 | major / Machine | major / Measurement | ✓ | ✗ | 100% | 2 |  |
| EVAL-030 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 2 |  |
