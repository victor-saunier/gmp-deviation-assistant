# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v3`

| Metric | Result |
|---|---|
| Severity accuracy | 15/24 (62%) |
| Root-cause (6M) accuracy | 19/24 (79%) |
| Abstention correct (should abstain) | 5/6 (83%) |
| False abstentions (answerable) | 1/24 (4%) |
| Required-document recall | 0.561 |
| Similar-deviation recall (extra) | 0.0 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 66.5 |
| Mean tokens per draft (prompt / completion) | 13415 / 2143.533 |
| Citation support rate (judge: `openai/gpt-oss-20b`, `judge_v1`) | 24/107 (22%); partial 15, unsupported 68 |
| Judge vs spot-check sheet | 15/20 agree |

30 cases. Severity and root cause are scored on 24 answerable cases: one case moves them by 4.2 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| EVAL-001 | major / Material | minor / Material | ✗ | ✓ | 50% | 3 |  |
| EVAL-002 | minor / Material | minor / Material | ✓ | ✓ | 67% | 3 |  |
| EVAL-003 | major / Man | minor / Man | ✗ | ✓ | 67% | 4 |  |
| EVAL-004 | abstain | abstain | ✓ |  |  | 1 |  |
| EVAL-005 | minor / Measurement | major / Measurement | ✗ | ✓ | 67% | 3 |  |
| EVAL-006 | critical / Measurement | critical / Man | ✓ | ✗ | 50% | 2 |  |
| EVAL-007 | minor / Environment | minor / Environment | ✓ | ✓ | 67% | 3 |  |
| EVAL-008 | minor / Man | minor / Man | ✓ | ✓ | 67% | 3 |  |
| EVAL-009 | abstain | abstain | ✓ |  |  | 3 |  |
| EVAL-010 | major / Environment | minor / Environment | ✗ | ✓ | 67% | 3 |  |
| EVAL-011 | critical / Method | critical / Machine | ✓ | ✗ | 50% | 3 |  |
| EVAL-012 | minor / Measurement | minor / Measurement | ✓ | ✓ | 67% | 1 |  |
| EVAL-013 | major / Machine | major / Machine | ✓ | ✓ | 67% | 2 |  |
| EVAL-014 | major / Measurement | minor / Measurement | ✗ | ✓ | 50% | 4 |  |
| EVAL-015 | abstain | abstain | ✓ |  |  | 3 |  |
| EVAL-016 | major / Method | major / Measurement | ✓ | ✗ | 50% | 3 |  |
| EVAL-017 | critical / Man | major / Man | ✗ | ✓ | 67% | 3 |  |
| EVAL-018 | abstain | abstain | ✓ |  |  | 1 |  |
| EVAL-019 | major / Machine | major / Machine | ✓ | ✓ | 67% | 4 |  |
| EVAL-020 | minor / Material | minor / Material | ✓ | ✓ | 50% | 2 |  |
| EVAL-021 | major / Environment | minor / Environment | ✗ | ✓ | 40% | 6 |  |
| EVAL-022 | critical / Method | major / Method | ✗ | ✓ | 50% | 3 |  |
| EVAL-023 | abstain | major / Measurement | ✗ |  |  | 3 |  |
| EVAL-024 | minor / Machine | minor / Machine | ✓ | ✓ | 67% | 3 |  |
| EVAL-025 | critical / Material | critical / Machine | ✓ | ✗ | 40% | 4 |  |
| EVAL-026 | minor / Man | minor / Man | ✓ | ✓ | 50% | 1 |  |
| EVAL-027 | minor / Method | minor / Method | ✓ | ✓ | 67% | 2 |  |
| EVAL-028 | abstain | abstain | ✓ |  |  | 4 |  |
| EVAL-029 | major / Machine | major / Machine | ✓ | ✓ | 67% | 3 |  |
| EVAL-030 | minor / Environment | abstain | ✗ | ✗ | 0% | 4 |  |
