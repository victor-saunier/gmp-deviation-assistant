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
M0 (data), M1 (retrieval), M2 (agent), M3 (evaluation) and M4 (review UI and audit trail)
are done. Next: improving draft quality (prompt v4) and a second model run.

## Repository layout
| Path | Content | Milestone |
|---|---|---|
| `data/` | Fictional SOPs, regulation summaries, past deviations (indexed for retrieval) | M0 |
| `eval/cases/` | 30 held-out evaluation cases — **never indexed** | M0 |
| `scripts/check_data.py` | Data validation + review summary tables | M0 |
| `backend/` | Corpus loader, section chunks, hybrid search (BM25 + embeddings, RRF), LLM client, agent; later API | M1–M2 |
| `prompts/` | Versioned prompts | M2 |
| `eval/run.py` | Evaluation runner | M3 |
| `frontend/` | React review UI (Vite, TypeScript, Tailwind) | M4 |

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
.\.venv\Scripts\python -m eval.run --provider ollama
```
Runs the agent on the 30 held-out cases (it sees only the intake fields, never the labels)
and writes `eval/results/<provider>-<prompt version>/`: one raw file per case, then
`results.json` and `results.md`. Groq's free tier allows about 6 drafts a day, so the run
stops cleanly when the quota is used up; the same command the next day carries on where it
stopped. `--cases EVAL-001 EVAL-004` runs a subset. Scoring rules are in `eval/README.md`.

Citation support is checked by a second model, the judge (`JUDGE_MODEL` in `.env`):
```powershell
.\.venv\Scripts\python -m eval.judge eval\results\ollama-investigation_v3
.\.venv\Scripts\python -m eval.judge eval\results\ollama-investigation_v3 --sample 20
.\.venv\Scripts\python -m eval.judge eval\results\ollama-investigation_v3 --agreement
```
The second command writes a blind spot-check sheet (`spot_check.csv`) to fill in by hand;
the third compares it with the judge. `python -m eval.score <run folder>` rebuilds the tables.

### Results (local model)
Ollama `qwen3:8b` (thinking on, 12k context) on a laptop RTX 4060, all 30 held-out cases.
Citation support judged by `openai/gpt-oss-20b`. With 30 cases, one case is about 3 points.

| Metric | Prompt v1 | Prompt v2 | Prompt v3 |
|---|---|---|---|
| Abstention correct (6 cases) | 6/6 | 6/6 | 5/6 |
| Root-cause (6M) accuracy (24 cases) | 10/24 | 13/24 | 19/24 |
| Severity accuracy (24 cases) | 7/24 | 8/24 | 15/24 |
| Failed runs (no valid draft) | 8/30 | 4/30 | 0/30 |
| False abstentions | 1/24 | 2/24 | 1/24 |
| Required-document recall | 0.32 | 0.39 | 0.56 |
| Citation support rate | 9/87 (10 %) | 17/83 (20 %) | 24/107 (22 %) |
| Median time per case | 94 s | 94 s | 67 s |
| Similar past deviations found (recall) | 0.26 | 0.31 | 0.00 |
| Judge vs spot-check sheet, 20 pairs (second-model check) | – | – | 15/20 agree |

v2 tells the model its step budget and to read a section before citing an ID it only saw
inside another passage. v3 gives the core severity and 6M rules up front, sends a draft back
if its severity has no rule ID, and adds two worked examples. Each prompt was chosen on the
3 demo deviations and 8 practice cases (`examples/practice/`), never on eval cases; every
version was run once on the eval set and all versions are reported. On the practice cases v3
went from 5/7 to 6/7 on severity and 4/7 to 6/7 on root cause.

The spot-check sheet for v3 was labelled by a second model (Claude), not by a person, so it
is a second-model check of the judge, not a human review. It agreed with the judge on 15 of
20 pairs; the judge was more lenient in all 5 disagreements. A human-labelled sheet is planned.
With v3 the agent rarely searches past deviations (2 of 30 cases), which is why similar-deviation
recall is 0.0; this is the first thing to improve.

Reading the results: v3 fixed most root-cause errors and every failed run. Most remaining
severity errors rate the deviation one level too low (7 of 9: major as minor, or critical
as major), and many citations still do not
support the claim they are attached to. That is why the tool only drafts and a qualified
person decides. The cloud comparison
(Groq `openai/gpt-oss-120b`) is running within the free quota and will be added here.

## Review app (M4)
Needs Python (above) and Node.js LTS (`winget install OpenJS.NodeJS.LTS`).
```powershell
.\scripts\start.ps1
```
This starts the API in a second window and the UI at http://localhost:5173.

- **Deviations**: every recorded deviation with its status, the AI proposal and the decision.
- **New deviation**: the intake form; saving can start the AI draft straight away.
- **Review**: the report, the AI draft and the full text of every cited passage side by side
  (click a citation to highlight its source; the SOP-002 rule line the draft names is marked).
  The reviewer types their name and approves, edits then approves, or rejects with a reason;
  the page then shows "AI proposed / Human decided" field by field.
- **Audit trail**: every entry with its hash, a **Verify chain** button and CSV/JSON export.
- **Evaluation**: the v1 / v2 / v3 results table from `eval/results/`.

When editing, the reviewer can also change the citations (only existing corpus sections are
accepted). A recorded decision is never overwritten: **Correct this decision** adds a new,
reasoned decision that supersedes it, and both stay on record and in the audit trail.

| Deviations | Review: AI proposed / Human decided |
|---|---|
| ![Deviations list](docs/img/m4-list.png) | ![Review page](docs/img/m4-review.png) |
| **Audit trail: chain verified** | **Evaluation results** |
| ![Audit trail](docs/img/m4-audit.png) | ![Evaluation](docs/img/m4-results.png) |

### Prepare a demo
Stop the API first (the database file is in use while it runs), then:
```powershell
.\.venv\Scripts\python -m backend.demo --fresh --provider ollama
```
This keeps the old database as a backup, records the 3 demo deviations (`examples/DEMO-*.yaml`)
through the API and drafts them (about 3 minutes the first time, instant afterwards because
answers are cached). They wait in the list for a reviewer. To show that tampering is caught,
`python -m backend.demo --tamper 3` rewrites audit entry #3 directly in the database, as someone
with access to the file could; **Verify chain** then turns red and names entry #3.

### API
To start only the API:
```powershell
.\.venv\Scripts\python -m uvicorn backend.api:create_app --factory --port 8000
```
```powershell
.\.venv\Scripts\python -m pip install -e ".[dev]"
.\.venv\Scripts\python -m uvicorn backend.api:create_app --factory --port 8000
```
Open http://localhost:8000/docs to try every endpoint in the browser. Data goes to `app.db`
(SQLite, git-ignored; `APP_DB` in `.env` changes the path).

| Endpoint | What it does |
|---|---|
| `POST /api/deviations` | Record a new deviation (intake fields); the app gives it an ID |
| `GET /api/deviations` | List deviations with the AI proposal and the reviewer's decision |
| `POST /api/deviations/{id}/investigate` | Start the AI draft in the background (about 1 minute locally) |
| `GET /api/deviations/{id}` | Deviation, AI draft with its run details, full text of every cited passage, decision, audit entries |
| `POST /api/deviations/{id}/decision` | Reviewer's typed name and `approve`, `edit_approve` or `reject`; a reason is required to edit or reject |
| `GET /api/audit`, `/api/audit/verify`, `/api/audit/export?format=csv` | Audit trail, chain check, export (CSV or JSON) |
| `GET /api/eval/results` | Committed evaluation results, for the results page |

The AI draft is never overwritten: the human decision is stored next to it, so the record
always shows what the AI proposed and what the person decided. Every step (deviation created,
draft started, AI draft with model, prompt version and retrieved passages, decision with reason)
is one entry of an **append-only audit trail**: the database refuses edits and deletes, and
each entry carries a SHA-256 hash of its content plus the previous entry's hash. `verify`
recomputes the chain and names the first entry that was changed or removed, even if someone
edited the database file directly (tested in `tests/test_api.py`). There is no login: the
reviewer types their name, which a real system would replace with authenticated e-signatures.

## License
MIT, see [LICENSE](LICENSE). This covers the code and the fictional data.
The regulation summaries in `data/regulations/` are paraphrases written for this project. Each one
links to its official source; the official texts belong to their publishers.
