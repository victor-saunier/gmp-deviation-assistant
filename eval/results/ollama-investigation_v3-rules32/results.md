# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v3`

| Metric | Result |
|---|---|
| Severity accuracy | 14/24 (58%) |
| Root-cause (6M) accuracy | 20/24 (83%) |
| Abstention correct (should abstain) | 6/6 (100%) |
| False abstentions (answerable) | 1/24 (4%) |
| Required-document recall | 0.553 |
| Similar-deviation recall (extra) | 0.095 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 71.9 |
| Mean tokens per draft (prompt / completion) | 15264.133 / 2250.6 |
| Citation support rate (judge: `openai/gpt-oss-20b`, `judge_v1`) | 17/96 (18%); partial 14, unsupported 65 |

30 cases. Severity and root cause are scored on 24 answerable cases: one case moves them by 4.2 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| EVAL-001 | major / Material | major / Material | ✓ | ✓ | 50% | 2 |  |
| EVAL-002 | minor / Material | minor / Material | ✓ | ✓ | 67% | 4 |  |
| EVAL-003 | major / Man | minor / Man | ✗ | ✓ | 67% | 5 |  |
| EVAL-004 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-005 | minor / Measurement | major / Measurement | ✗ | ✓ | 67% | 2 |  |
| EVAL-006 | critical / Measurement | major / Measurement | ✗ | ✓ | 50% | 1 |  |
| EVAL-007 | minor / Environment | minor / Environment | ✓ | ✓ | 67% | 2 |  |
| EVAL-008 | minor / Man | minor / Man | ✓ | ✓ | 67% | 3 |  |
| EVAL-009 | abstain | abstain | ✓ |  |  | 3 |  |
| EVAL-010 | major / Environment | minor / Man | ✗ | ✗ | 67% | 4 |  |
| EVAL-011 | critical / Method | major / Machine | ✗ | ✗ | 50% | 4 |  |
| EVAL-012 | minor / Measurement | minor / Measurement | ✓ | ✓ | 67% | 1 |  |
| EVAL-013 | major / Machine | major / Machine | ✓ | ✓ | 67% | 3 |  |
| EVAL-014 | major / Measurement | minor / Measurement | ✗ | ✓ | 50% | 3 |  |
| EVAL-015 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-016 | major / Method | major / Material | ✓ | ✗ | 50% | 4 |  |
| EVAL-017 | critical / Man | major / Man | ✗ | ✓ | 67% | 4 |  |
| EVAL-018 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-019 | major / Machine | major / Machine | ✓ | ✓ | 67% | 3 |  |
| EVAL-020 | minor / Material | minor / Material | ✓ | ✓ | 50% | 4 |  |
| EVAL-021 | major / Environment | minor / Environment | ✗ | ✓ | 40% | 4 |  |
| EVAL-022 | critical / Method | critical / Method | ✓ | ✓ | 50% | 1 |  |
| EVAL-023 | abstain | abstain | ✓ |  |  | 3 |  |
| EVAL-024 | minor / Machine | minor / Machine | ✓ | ✓ | 67% | 3 |  |
| EVAL-025 | critical / Material | critical / Material | ✓ | ✓ | 20% | 6 |  |
| EVAL-026 | minor / Man | minor / Man | ✓ | ✓ | 50% | 2 |  |
| EVAL-027 | minor / Method | major / Method | ✗ | ✓ | 67% | 7 |  |
| EVAL-028 | abstain | abstain | ✓ |  |  | 1 |  |
| EVAL-029 | major / Machine | major / Machine | ✓ | ✓ | 67% | 3 |  |
| EVAL-030 | minor / Environment | abstain | ✗ | ✗ | 0% | 3 |  |
