# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4_3`

| Metric | Result |
|---|---|
| Severity accuracy | 18/24 (75%) |
| Root-cause (6M) accuracy | 20/24 (83%) |
| Abstention correct (should abstain) | 5/6 (83%) |
| False abstentions (answerable) | 1/24 (4%) |
| Required-document recall | 0.792 |
| Similar-deviation recall (extra) | 0.571 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 128.2 |
| Mean tokens per draft (prompt / completion) | 14579.133 / 2387.267 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

30 cases. Severity and root cause are scored on 24 answerable cases: one case moves them by 4.2 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| EVAL-001 | major / Material | major / Material | ✓ | ✓ | 75% | 3 |  |
| EVAL-002 | minor / Material | critical / Material | ✗ | ✓ | 100% | 2 |  |
| EVAL-003 | major / Man | minor / Method | ✗ | ✗ | 67% | 3 |  |
| EVAL-004 | abstain | abstain | ✓ |  |  | 0 |  |
| EVAL-005 | minor / Measurement | minor / Measurement | ✓ | ✓ | 100% | 4 |  |
| EVAL-006 | critical / Measurement | critical / Measurement | ✓ | ✓ | 75% | 2 |  |
| EVAL-007 | minor / Environment | major / Environment | ✗ | ✓ | 100% | 2 |  |
| EVAL-008 | minor / Man | minor / Man | ✓ | ✓ | 100% | 3 |  |
| EVAL-009 | abstain | abstain | ✓ |  |  | 0 |  |
| EVAL-010 | major / Environment | minor / Environment | ✗ | ✓ | 67% | 2 |  |
| EVAL-011 | critical / Method | critical / Machine | ✓ | ✗ | 75% | 2 |  |
| EVAL-012 | minor / Measurement | minor / Measurement | ✓ | ✓ | 100% | 3 |  |
| EVAL-013 | major / Machine | major / Machine | ✓ | ✓ | 100% | 2 |  |
| EVAL-014 | major / Measurement | critical / Measurement | ✗ | ✓ | 75% | 2 |  |
| EVAL-015 | abstain | major / Machine | ✗ |  |  | 2 |  |
| EVAL-016 | major / Method | major / Material | ✓ | ✗ | 75% | 3 |  |
| EVAL-017 | critical / Man | critical / Man | ✓ | ✓ | 100% | 2 |  |
| EVAL-018 | abstain | abstain | ✓ |  |  | 0 |  |
| EVAL-019 | major / Machine | major / Machine | ✓ | ✓ | 100% | 2 |  |
| EVAL-020 | minor / Material | minor / Material | ✓ | ✓ | 75% | 3 |  |
| EVAL-021 | major / Environment | abstain | ✗ | ✗ | 0% | 0 |  |
| EVAL-022 | critical / Method | critical / Method | ✓ | ✓ | 50% | 3 |  |
| EVAL-023 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-024 | minor / Machine | minor / Machine | ✓ | ✓ | 100% | 2 |  |
| EVAL-025 | critical / Material | critical / Material | ✓ | ✓ | 60% | 3 |  |
| EVAL-026 | minor / Man | minor / Man | ✓ | ✓ | 75% | 2 |  |
| EVAL-027 | minor / Method | minor / Method | ✓ | ✓ | 67% | 2 |  |
| EVAL-028 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-029 | major / Machine | major / Machine | ✓ | ✓ | 67% | 2 |  |
| EVAL-030 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 2 |  |
