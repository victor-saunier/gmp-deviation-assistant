# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v2`

| Metric | Result |
|---|---|
| Severity accuracy | 8/24 (33%) |
| Root-cause (6M) accuracy | 13/24 (54%) |
| Abstention correct (should abstain) | 6/6 (100%) |
| False abstentions (answerable) | 2/24 (8%) |
| Required-document recall | 0.387 |
| Similar-deviation recall (extra) | 0.31 |
| Failed runs (no draft) | 4 ['EVAL-001', 'EVAL-010', 'EVAL-017', 'EVAL-025'] |
| Median latency, live runs (s) | 93.8 |
| Mean tokens per draft (prompt / completion) | 17316.467 / 2788.967 |
| Citation support rate (judge: `openai/gpt-oss-20b`, `judge_v1`) | 17/83 (20%); partial 12, unsupported 54 |

30 cases. Severity and root cause are scored on 24 answerable cases: one case moves them by 4.2 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| EVAL-001 | major / Material | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-002 | minor / Material | major / Material | ✗ | ✓ | 33% | 5 |  |
| EVAL-003 | major / Man | major / Man | ✓ | ✓ | 33% | 5 |  |
| EVAL-004 | abstain | abstain | ✓ |  |  | 1 |  |
| EVAL-005 | minor / Measurement | major / Measurement | ✗ | ✓ | 100% | 5 |  |
| EVAL-006 | critical / Measurement | major / Machine | ✗ | ✗ | 75% | 5 |  |
| EVAL-007 | minor / Environment | major / Environment | ✗ | ✓ | 100% | 6 |  |
| EVAL-008 | minor / Man | major / Man | ✗ | ✓ | 67% | 5 |  |
| EVAL-009 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-010 | major / Environment | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-011 | critical / Method | critical / Machine | ✓ | ✗ | 50% | 4 |  |
| EVAL-012 | minor / Measurement | major / Material | ✗ | ✗ | 67% | 4 |  |
| EVAL-013 | major / Machine | major / Machine | ✓ | ✓ | 100% | 8 |  |
| EVAL-014 | major / Measurement | major / Measurement | ✓ | ✓ | 25% | 5 |  |
| EVAL-015 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-016 | major / Method | major / Material | ✓ | ✗ | 25% | 4 |  |
| EVAL-017 | critical / Man | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-018 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-019 | major / Machine | major / Machine | ✓ | ✓ | 33% | 5 |  |
| EVAL-020 | minor / Material | major / Material | ✗ | ✓ | 25% | 5 |  |
| EVAL-021 | major / Environment | minor / Environment | ✗ | ✓ | 20% | 3 |  |
| EVAL-022 | critical / Method | critical / Method | ✓ | ✓ | 25% | 6 |  |
| EVAL-023 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-024 | minor / Machine | major / Machine | ✗ | ✓ | 67% | 8 |  |
| EVAL-025 | critical / Material | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-026 | minor / Man | minor / Man | ✓ | ✓ | 50% | 5 |  |
| EVAL-027 | minor / Method | abstain | ✗ | ✗ | 0% | 2 |  |
| EVAL-028 | abstain | abstain | ✓ |  |  | 1 |  |
| EVAL-029 | major / Machine | critical / Method | ✗ | ✗ | 33% | 4 |  |
| EVAL-030 | minor / Environment | abstain | ✗ | ✗ | 0% | 2 |  |
