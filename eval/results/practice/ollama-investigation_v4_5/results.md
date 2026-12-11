# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4_5`

| Metric | Result |
|---|---|
| Severity accuracy | 12/15 (80%) |
| Root-cause (6M) accuracy | 14/15 (93%) |
| Abstention correct (should abstain) | 4/4 (100%) |
| False abstentions (answerable) | 0/15 (0%) |
| Required-document recall | 0.878 |
| Similar-deviation recall (extra) | 0.667 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 103.8 |
| Mean tokens per draft (prompt / completion) | 11898.684 / 2300.947 |
| Citation support rate (judge: `openai/gpt-oss-20b`, `judge_v1`) | 14/72 (19%); partial 12, unsupported 46 |
| Quotes found in the cited passage (code check) | 63/72 (88%) |

19 cases. Severity and root cause are scored on 15 answerable cases: one case moves them by 6.7 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| PRACTICE-001 | minor / Man | major / Man | ✗ | ✓ | 67% | 2 |  |
| PRACTICE-002 | major / Machine | major / Machine | ✓ | ✓ | 100% | 3 |  |
| PRACTICE-003 | minor / Material | major / Material | ✗ | ✓ | 100% | 2 |  |
| PRACTICE-004 | critical / Measurement | critical / Measurement | ✓ | ✓ | 75% | 2 |  |
| PRACTICE-005 | major / Environment | major / Machine | ✓ | ✗ | 100% | 2 |  |
| PRACTICE-006 | minor / Man | minor / Man | ✓ | ✓ | 100% | 1 |  |
| PRACTICE-007 | major / Method | major / Method | ✓ | ✓ | 100% | 1 |  |
| PRACTICE-008 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-009 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-010 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-011 | abstain | abstain | ✓ |  |  | 0 |  |
| PRACTICE-012 | major / Environment | major / Environment | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-013 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 1 |  |
| PRACTICE-014 | major / Material | major / Material | ✓ | ✓ | 100% | 2 |  |
| PRACTICE-015 | major / Environment | major / Environment | ✓ | ✓ | 100% | 1 |  |
| PRACTICE-016 | minor / Measurement | major / Measurement | ✗ | ✓ | 75% | 2 |  |
| PRACTICE-017 | minor / Method | minor / Method | ✓ | ✓ | 67% | 1 |  |
| PRACTICE-018 | minor / Man | minor / Man | ✓ | ✓ | 67% | 4 |  |
| PRACTICE-019 | minor / Environment | minor / Environment | ✓ | ✓ | 67% | 5 |  |
