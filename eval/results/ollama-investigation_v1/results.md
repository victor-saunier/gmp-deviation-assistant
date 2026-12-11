# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v1`

| Metric | Result |
|---|---|
| Severity accuracy | 7/24 (29%) |
| Root-cause (6M) accuracy | 10/24 (42%) |
| Abstention correct (should abstain) | 6/6 (100%) |
| False abstentions (answerable) | 1/24 (4%) |
| Required-document recall | 0.318 |
| Similar-deviation recall (extra) | 0.262 |
| Failed runs (no draft) | 8 ['EVAL-006', 'EVAL-008', 'EVAL-011', 'EVAL-013', 'EVAL-014', 'EVAL-017', 'EVAL-029', 'EVAL-030'] |
| Median latency, live runs (s) | 94.2 |
| Mean tokens per draft (prompt / completion) | 16687.2 / 2813.933 |
| Citation support rate (judge: `openai/gpt-oss-20b`, `judge_v1`) | 9/87 (10%); partial 14, unsupported 64 |

30 cases. Severity and root cause are scored on 24 answerable cases: one case moves them by 4.2 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| EVAL-001 | major / Material | critical / Material | ✗ | ✓ | 50% | 4 |  |
| EVAL-002 | minor / Material | major / Machine | ✗ | ✗ | 33% | 5 |  |
| EVAL-003 | major / Man | major / Method | ✓ | ✗ | 100% | 3 |  |
| EVAL-004 | abstain | abstain | ✓ |  |  | 1 |  |
| EVAL-005 | minor / Measurement | major / Machine | ✗ | ✗ | 33% | 3 |  |
| EVAL-006 | critical / Measurement | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-007 | minor / Environment | major / Environment | ✗ | ✓ | 67% | 4 |  |
| EVAL-008 | minor / Man | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-009 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-010 | major / Environment | major / Environment | ✓ | ✓ | 33% | 3 |  |
| EVAL-011 | critical / Method | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-012 | minor / Measurement | major / Measurement | ✗ | ✓ | 33% | 4 |  |
| EVAL-013 | major / Machine | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-014 | major / Measurement | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-015 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-016 | major / Method | critical / Material | ✗ | ✗ | 75% | 5 |  |
| EVAL-017 | critical / Man | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-018 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-019 | major / Machine | major / Machine | ✓ | ✓ | 67% | 2 |  |
| EVAL-020 | minor / Material | major / Material | ✗ | ✓ | 50% | 4 |  |
| EVAL-021 | major / Environment | major / Environment | ✓ | ✓ | 60% | 6 |  |
| EVAL-022 | critical / Method | critical / Method | ✓ | ✓ | 25% | 8 |  |
| EVAL-023 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-024 | minor / Machine | minor / Machine | ✓ | ✓ | 67% | 3 |  |
| EVAL-025 | critical / Material | critical / Machine | ✓ | ✗ | 20% | 3 |  |
| EVAL-026 | minor / Man | major / Man | ✗ | ✓ | 50% | 4 |  |
| EVAL-027 | minor / Method | abstain | ✗ | ✗ | 0% | 2 |  |
| EVAL-028 | abstain | abstain | ✓ |  |  | 2 |  |
| EVAL-029 | major / Machine | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
| EVAL-030 | minor / Environment | failed | ✗ | ✗ | 0% | 8 | no valid draft after 8 steps |
