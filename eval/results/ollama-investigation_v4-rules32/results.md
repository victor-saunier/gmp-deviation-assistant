# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4`

| Metric | Result |
|---|---|
| Severity accuracy | 20/24 (83%) |
| Root-cause (6M) accuracy | 21/24 (88%) |
| Abstention correct (should abstain) | 3/6 (50%) |
| False abstentions (answerable) | 0/24 (0%) |
| Required-document recall | 0.842 |
| Similar-deviation recall (extra) | 0.571 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 116.3 |
| Mean tokens per draft (prompt / completion) | 14998.133 / 1952.367 |
| Citation support rate (judge: `openai/gpt-oss-20b`, `judge_v1`) | 38/178 (21%); partial 39, unsupported 101 |

30 cases. Severity and root cause are scored on 24 answerable cases: one case moves them by 4.2 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| EVAL-001 | major / Material | major / Material | ✓ | ✓ | 75% | 4 |  |
| EVAL-002 | minor / Material | critical / Material | ✗ | ✓ | 100% | 2 |  |
| EVAL-003 | major / Man | minor / Man | ✗ | ✓ | 67% | 3 |  |
| EVAL-004 | abstain | abstain | ✓ |  |  | 4 |  |
| EVAL-005 | minor / Measurement | major / Measurement | ✗ | ✓ | 100% | 1 |  |
| EVAL-006 | critical / Measurement | critical / Measurement | ✓ | ✓ | 75% | 3 |  |
| EVAL-007 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 4 |  |
| EVAL-008 | minor / Man | minor / Man | ✓ | ✓ | 100% | 3 |  |
| EVAL-009 | abstain | minor / Man | ✗ |  |  | 2 |  |
| EVAL-010 | major / Environment | major / Environment | ✓ | ✓ | 100% | 2 |  |
| EVAL-011 | critical / Method | critical / Machine | ✓ | ✗ | 75% | 2 |  |
| EVAL-012 | minor / Measurement | major / Measurement | ✗ | ✓ | 100% | 3 |  |
| EVAL-013 | major / Machine | major / Machine | ✓ | ✓ | 100% | 2 |  |
| EVAL-014 | major / Measurement | major / Measurement | ✓ | ✓ | 75% | 2 |  |
| EVAL-015 | abstain | major / Material | ✗ |  |  | 3 |  |
| EVAL-016 | major / Method | major / Material | ✓ | ✗ | 75% | 2 |  |
| EVAL-017 | critical / Man | critical / Man | ✓ | ✓ | 100% | 2 |  |
| EVAL-018 | abstain | major / Man | ✗ |  |  | 2 |  |
| EVAL-019 | major / Machine | major / Machine | ✓ | ✓ | 100% | 2 |  |
| EVAL-020 | minor / Material | minor / Material | ✓ | ✓ | 75% | 2 |  |
| EVAL-021 | major / Environment | major / Environment | ✓ | ✓ | 60% | 2 |  |
| EVAL-022 | critical / Method | critical / Method | ✓ | ✓ | 75% | 2 |  |
| EVAL-023 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-024 | minor / Machine | minor / Machine | ✓ | ✓ | 100% | 2 |  |
| EVAL-025 | critical / Material | critical / Material | ✓ | ✓ | 60% | 2 |  |
| EVAL-026 | minor / Man | minor / Man | ✓ | ✓ | 75% | 2 |  |
| EVAL-027 | minor / Method | minor / Method | ✓ | ✓ | 67% | 1 |  |
| EVAL-028 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-029 | major / Machine | major / Method | ✓ | ✗ | 67% | 2 |  |
| EVAL-030 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 2 |  |
