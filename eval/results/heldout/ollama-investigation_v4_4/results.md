# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4_4`

| Metric | Result |
|---|---|
| Severity accuracy | 6/8 (75%) |
| Root-cause (6M) accuracy | 7/8 (88%) |
| Abstention correct (should abstain) | 2/2 (100%) |
| False abstentions (answerable) | 1/8 (12%) |
| Required-document recall | 0.792 |
| Similar-deviation recall (extra) | 1.0 |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 57.0 |
| Mean tokens per draft (prompt / completion) | 11934 / 1632.1 |
| Citation support rate (judge: `openai/gpt-oss-20b`, `judge_v1`) | 14/39 (36%); partial 8, unsupported 17 |

10 cases. Severity and root cause are scored on 8 answerable cases: one case moves them by 12.5 points, so small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| HELD-001 | minor / Environment | minor / Environment | ✓ | ✓ | 100% | 3 |  |
| HELD-002 | critical / Measurement | abstain | ✗ | ✗ | 0% | 0 |  |
| HELD-003 | minor / Machine | minor / Machine | ✓ | ✓ | 67% | 2 |  |
| HELD-004 | major / Man | major / Man | ✓ | ✓ | 100% | 2 |  |
| HELD-005 | major / Man | major / Man | ✓ | ✓ | 67% | 1 |  |
| HELD-006 | critical / Man | critical / Man | ✓ | ✓ | 100% | 3 |  |
| HELD-007 | minor / Method | major / Method | ✗ | ✓ | 100% | 2 |  |
| HELD-008 | major / Material | major / Material | ✓ | ✓ | 100% | 2 |  |
| HELD-009 | abstain | abstain | ✓ |  |  | 2 |  |
| HELD-010 | abstain | abstain | ✓ |  |  | 0 |  |
