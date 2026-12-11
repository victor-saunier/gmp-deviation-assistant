# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4_5`

| Metric | Result |
|---|---|
| Severity accuracy | 7/8 (88%) |
| Root-cause (6M) accuracy | 7/8 (88%) |
| Abstention correct (should abstain) | 2/2 (100%) |
| False abstentions (answerable) | 1/8 (12%) |
| Required-document recall | 0.75 |
| Similar-deviation recall (extra) | 1.0 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 85.0 |
| Mean tokens per draft (prompt / completion) | 8043.4 / 1510.2 |
| Citation support rate (judge: `openai/gpt-oss-20b`, `judge_v1`) | 4/33 (12%); partial 10, unsupported 19 |
| Quotes found in the cited passage (code check) | 26/33 (79%) |

10 cases. Severity and root cause are scored on 8 answerable cases: one case moves them by 12.5 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| HELD-001 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 1 |  |
| HELD-002 | critical / Measurement | abstain | ✗ | ✗ | 0% | 0 |  |
| HELD-003 | minor / Machine | minor / Machine | ✓ | ✓ | 100% | 2 |  |
| HELD-004 | major / Man | major / Man | ✓ | ✓ | 100% | 1 |  |
| HELD-005 | major / Man | major / Man | ✓ | ✓ | 100% | 1 |  |
| HELD-006 | critical / Man | critical / Man | ✓ | ✓ | 67% | 1 |  |
| HELD-007 | minor / Method | minor / Method | ✓ | ✓ | 67% | 1 |  |
| HELD-008 | major / Material | major / Material | ✓ | ✓ | 67% | 2 |  |
| HELD-009 | abstain | abstain | ✓ |  |  | 2 |  |
| HELD-010 | abstain | abstain | ✓ |  |  | 0 |  |
