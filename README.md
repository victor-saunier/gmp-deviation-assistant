# GMP Deviation Assistant

A GenAI **decision-support** tool that drafts deviation investigations for a fictional
autoinjector (combination product) manufacturing site. The AI only drafts: it suggests
severity, root-cause category, similar past deviations and CAPA, each claim backed by a
citation. A qualified human reviewer always decides, and every step is recorded in an
audit trail. The project's core is a measured evaluation on a held-out test set.

> **Data disclaimer:** everything in this repository is fictional or public.
> "Helvion Injectables AG" is a **fictional** site. No real company's data is used.
>
> **Regulatory positioning:** this project is *inspired by GAMP 5 and EU GMP draft Annex 22*.
> It is **not** a validated system and makes no compliance claim.

## Status
Work in progress. M0 (data), M1 (retrieval) and M2 (agent) are done; M3 (evaluation) is in progress.

## Repository layout
| Path | Content | Milestone |
|---|---|---|
| `data/` | Fictional SOPs, regulation summaries, past deviations (indexed for retrieval) | M0 |
| `eval/cases/` | 30 held-out evaluation cases — **never indexed** | M0 |
| `scripts/check_data.py` | Data validation + review summary tables | M0 |
| `backend/` | Corpus loader, section chunks, hybrid search (BM25 + embeddings, RRF), LLM client, agent; later API | M1–M2 |
| `prompts/` | Versioned prompts | M2 |
| `eval/run.py` | Evaluation runner | M3 |
| `frontend/` | React review UI | M4 |

## Setup (Windows, PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python scripts\check_data.py
```

## Search the corpus (M1)
```powershell
.\.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python -m backend.search "pens left too long outside the cold room" --k 3
```
Each result carries a citation ID such as `SOP-007 §5.3`. Options: `--kind sop|reg|dev`
(repeatable) and `--mode hybrid|bm25|dense`. The first run downloads the embedding model
(`BAAI/bge-small-en-v1.5`, about 130 MB) and builds the index in `.chroma/` (about 30 s).
Tests that need the model are marked; `pytest -m "not model"` skips them.

## Draft an investigation (M2)
Copy `.env.example` to `.env` and fill in a free key and model ID (Gemini, Groq) or a local
Ollama model. No paid API is needed.
```powershell
.\.venv\Scripts\python -m backend.draft examples\DEMO-001.yaml --provider groq
```
The agent searches the SOPs, past deviations and regulations, then returns a validated
`InvestigationDraft` as JSON: severity, 6M root cause, similar past deviations and CAPA, each
claim with its own citation IDs, plus run details (model, prompt version, retrieved passages,
steps, tokens, time). Every citation must be a passage a tool returned in that run. When the
report lacks facts, the draft abstains and lists what is missing (`examples\DEMO-003.yaml`).
LLM answers are cached in `.llm_cache/`, so a re-run costs no quota. The draft is decision
support only: a qualified person reviews and decides.

## Evaluate (M3)
```powershell
.\.venv\Scripts\python -m eval.run --provider groq
```
Runs the agent on the 30 held-out cases (it sees only the intake fields, never the labels)
and writes `eval/results/<provider>-<prompt version>/`: one raw file per case, then
`results.json` and `results.md`. Groq's free tier allows about 10 drafts a day, so the run
stops cleanly when the quota is used up; the same command the next day carries on where it
stopped. `--cases EVAL-001 EVAL-004` runs a subset. Scoring rules are in `eval/README.md`.

Citation support is checked by a second model, the judge (`JUDGE_MODEL` in `.env`):
```powershell
.\.venv\Scripts\python -m eval.judge evalesults\groq-investigation_v1
.\.venv\Scripts\python -m eval.judge evalesults\groq-investigation_v1 --sample 20
.\.venv\Scripts\python -m eval.judge evalesults\groq-investigation_v1 --agreement
```
The second command writes a blind spot-check sheet (`spot_check.csv`) to fill in by hand;
the third compares it with the judge. `python -m eval.score <run folder>` rebuilds the tables.

## License
MIT, see [LICENSE](LICENSE). This covers the code and the fictional data.
The regulation summaries in `data/regulations/` are paraphrases written for this project. Each one
links to its official source; the official texts belong to their publishers.
