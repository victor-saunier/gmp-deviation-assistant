# Evaluation: ollama `qwen3-8b-12k`, prompt `investigation_v4`

| Metric | Result |
|---|---|
| Severity accuracy | n/a |
| Root-cause (6M) accuracy | n/a |
| Abstention correct (should abstain) | 2/3 (67%) |
| False abstentions (answerable) | n/a |
| Required-document recall | None |
| Similar-deviation recall (extra) | None |
| Failed runs (no draft) | 0  |
| Median latency, live runs (s) | 68.2 |
| Mean tokens per draft (prompt / completion) | 12311.667 / 1771.333 |
| Citation support rate | not judged yet (`python -m eval.judge`) |

3 cases. One case is about 3 points: small gaps are noise.

| Case | Expected | Draft | Sev | 6M | Docs | Steps | Error |
|---|---|---|---|---|---|---|---|
| PRACTICE-009 | abstain | abstain | ✓ |  |  | 2 |  |
| PRACTICE-010 | abstain | minor / Method | ✗ |  |  | 2 |  |
| PRACTICE-011 | abstain | abstain | ✓ |  |  | 2 |  |
