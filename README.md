# GMP Deviation Assistant

When something goes wrong on a pharmaceutical production line, someone must open a
**deviation**, rate how serious it is, find the root cause and propose corrective actions,
all by digging through SOPs and past cases. This project is a GenAI **decision-support**
tool that writes that first draft for a fictional autoinjector site: severity, 6M root
cause, similar past deviations and CAPA, **every claim backed by a citation**. A qualified
person always decides, and every step is kept in a tamper-evident audit trail.
It runs on free tools only, with a local model on a laptop GPU.

## Results
Measured on **30 held-out cases** that the system never saw while it was built
(24 that should be drafted, 6 that should be refused). Local model `qwen3:8b` via Ollama
on a laptop RTX 4060. One case is about 4 points (1 of 24), so small gaps are noise.

<!-- RESULTS-HEADLINE -->
Both columns use the same rules (SOP-002 version 3.2) and the same 30 cases.

| What is measured | Prompt v3 | Prompt v4.4 |
|---|---|---|
| Severity right | 14/24 (58 %) | **19/24 (79 %)** |
| Root cause (6M) right | 20/24 (83 %) | 19/24 (79 %) |
| Refused when it should (missing facts, out of scope…) | 6/6 | 5/6 |
| Drafted a case it should have refused / refused a good case | 0 / 1 | 1 / 1 |
| Runs with no valid draft | 0/30 | 0/30 |
| Required documents cited (recall) | 0.55 | **0.77** |
| Similar past deviations found (recall) | 0.10 | **0.57** |
| Citations that really support their claim (judge model) | 18 % | pending |
| Median time per case | 72 s | 107 s |

v4.4 reads the matching process-SOP sections and the 3 closest past deviations before
drafting, asks a short "may I draft this?" question first, and code checks that a repeat
(rule E1) really is a repeat. The first version (v1, older rules) was at 29 % severity and
42 % root cause. The local model is not fully repeatable: two identical runs differ on about
7 of 24 answers, so gaps of 1 or 2 cases are noise. The gains on severity and on finding the
right documents and past cases are well beyond that. All versions are in [Evaluation](#evaluation).

**Current version: v4.5** is v4.4 plus a short quote under each citation, checked by code:
✓ when the quote is found in the cited passage, ⚠ when it is not (the app then shows the
closest real sentence). A ✓ proves the quote exists, not that it proves the claim. Both
versions were also run on 10 fresh cases written after tuning ended (`eval/heldout/`):

| What is measured (10 fresh cases) | v4.4 | v4.5 |
|---|---|---|
| Severity right | 6/8 | 7/8 |
| Root cause (6M) right | 7/8 | 7/8 |
| Refused when it should | 2/2 | 2/2 |
| Refused a good case | 1/8 | 1/8 |
| Required documents cited (recall) | 0.79 | 0.75 |
| Quotes found in the cited passage | – | 79 % |
| Median time per case | 57 s | 85 s |

Ten cases are very few: this confirms the direction, it does not measure it precisely.

**What this means:** the drafts are useful as a starting point but are wrong often enough
that a person must check every one. That is the design: the AI drafts, a human decides.

![Review page: AI proposal next to the cited passages](docs/img/m4-review.png)

> **Data disclaimer:** everything in this repository is fictional or public.
> "Helvion Injectables AG" is a **fictional** site. No real company's data is used.
>
> **Regulatory positioning:** this project is *inspired by GAMP 5 and EU GMP draft Annex 22*.
> It is **not** a validated system and makes no compliance claim. See
> [VALIDATION.md](VALIDATION.md) for the risk assessment, the requirement-to-test table and
> the known gaps.

## How it works
```mermaid
flowchart LR
    R["Deviation report<br/>(intake form)"] --> A["AI agent<br/>qwen3:8b, local"]
    A -- "search tools" --> S["Hybrid search<br/>BM25 + embeddings"]
    S --> C[("Corpus<br/>13 SOPs, 5 regulation summaries,<br/>50 past deviations")]
    A --> K{"Code checks<br/>valid schema, cited passage<br/>was really retrieved, rule named"}
    K -- "sent back to fix" --> A
    K --> D["Draft with citations<br/>or refusal with missing facts"]
    D --> U["Review UI (React)"]
    U --> H["Human reviewer<br/>approve / edit / reject + reason"]
    H --> L[("SQLite audit trail<br/>append-only, SHA-256 hash chain")]
    D --> L
    E["30 held-out eval cases<br/>never indexed"] -. "evaluation only" .-> A
```
1. A deviation is recorded through the intake form (or the API).
2. The agent reads the severity and root-cause rules, searches the SOPs, regulations and
   past deviations, and submits a structured draft.
3. Code, not the model, checks the draft: it must match the schema, every citation must be a
   passage the search really returned in this run, and the severity must name its rule.
   If not, the draft goes back to the model to fix. Each citation's quote is checked against
   the passage and marked ✓ or ⚠.
4. The reviewer sees the report, the draft and the full text of every cited passage side by
   side, then approves, edits or rejects with a reason.
5. Every step is an audit entry linked to the previous one by a hash, so any later change to
   the record is detected.

## Status
M0 (data), M1 (retrieval), M2 (agent), M3 (evaluation) and M4 (review UI and audit trail)
are done. M5 (validation notes, polish) is in progress. Prompt v4.5 is the current version.

## Run it (Windows, PowerShell)
Needs Python 3.11, Node.js LTS (`winget install OpenJS.NodeJS.LTS`) and
[Ollama](https://ollama.com) with `ollama pull qwen3:8b` (or a free Groq or Gemini key).
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python -m pip install -e ".[dev]"
copy .env.example .env          # choose the provider and model
.\.venv\Scripts\python -m pytest
.\scripts\start.ps1             # API in a second window, UI at http://localhost:5173
```

**Or with Docker (one command).** Needs Docker Desktop, and Ollama running on the same PC
(or a free Groq or Gemini key in `.env`):
```powershell
copy .env.example .env          # choose the provider and model
docker compose up --build       # then open http://localhost:8000
```
The first build takes about 10 minutes (it downloads CPU-only PyTorch and the embedding
model). The container reaches Ollama on the PC at `host.docker.internal:11434`. Deviations,
decisions, the audit trail and cached LLM answers are kept in Docker volumes, so they survive
a restart; `docker compose down -v` deletes them.

## Review app
Started with `.\scripts\start.ps1` (see [Run it](#run-it-windows-powershell)). Five pages:

- **Deviations**: every recorded deviation with its status, the AI proposal and the decision.
- **New deviation**: the intake form; saving can start the AI draft straight away.
- **Review**: the report, the AI draft and the full text of every cited passage side by side
  (click a citation to highlight its source; each citation shows its quote with ✓ (found in
  the passage) or ⚠ (not found); the SOP-002 rule line the draft names is marked).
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

## Evaluation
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

### All prompt versions (local model)
These runs (v1 to v3) used SOP-002 version 3.1. Version 3.2 added "Reading the table" notes; the v3 vs v4.4 comparison at the top uses 3.2.
Ollama `qwen3:8b` (thinking on, 12k context) on a laptop RTX 4060, all 30 held-out cases.
Citation support judged by `openai/gpt-oss-20b`. One case is about 4 points on severity and root cause (1 of 24).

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

## Limitations
- Not validated; no login or electronic signatures (the reviewer types a name).
- 30 home-made test cases: results are indicative, not proof. Prompts were tuned on
  separate practice cases, never on the test cases.
- One small local model; citation support is measured by another model, not yet by a person.
- Many citations still point to a real passage that does not fully support the claim.
- Full list and what a real validation would add: [VALIDATION.md](VALIDATION.md#5-known-gaps-what-a-real-validation-would-still-need).

## Repository layout
| Path | Content |
|---|---|
| `data/` | Fictional SOPs, regulation summaries, past deviations (indexed for search) |
| `eval/cases/` | 30 held-out evaluation cases, **never indexed** |
| `eval/heldout/` | 10 fresh held-out cases written after tuning, never indexed |
| `backend/` | Corpus, hybrid search, LLM client, agent, API, audit trail |
| `prompts/` | Versioned prompts |
| `eval/` | Evaluation runner, scorer, citation judge, results |
| `frontend/` | React review UI (Vite, TypeScript, Tailwind) |
| `scripts/` | Data checks, app start script |
| `VALIDATION.md` | Intended use, risks, requirement-to-test table, data integrity, gaps |

## Command-line tools
### Search the corpus
```powershell
.\.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python -m backend.search "pens left too long outside the cold room" --k 3
```
Each result carries a citation ID such as `SOP-007 §5.3`. Options: `--kind sop|reg|dev`
(repeatable) and `--mode hybrid|bm25|dense`. The first run downloads the embedding model
(`BAAI/bge-small-en-v1.5`, about 130 MB) and builds the index in `.chroma/` (about 30 s).
Tests that need the model are marked; `pytest -m "not model"` skips them.

### Draft one investigation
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

### API
To start only the API:
```powershell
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
