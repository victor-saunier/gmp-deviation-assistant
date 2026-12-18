# GMP Deviation Assistant

When something goes wrong on a pharmaceutical production line, someone must open a
**deviation**, rate how serious it is, find the root cause and propose corrective actions,
all by digging through SOPs and past cases. This project is a GenAI **decision-support**
tool that writes that first draft for a fictional autoinjector site: severity, 6M root
cause, similar past deviations and CAPA, **every claim backed by a citation**. A qualified
person always decides, and every step is kept in a tamper-evident audit trail.
It runs on free tools only, with a local model on a laptop GPU.

## Results
Local model `qwen3:8b` via Ollama on a laptop RTX 4060. Two test sets, both never indexed
for search, and the model only ever sees the intake fields, never the labels:

- **30 test cases** (`eval/cases/`, 24 to draft, 6 to refuse). Prompts were designed on
  separate practice cases, but from v4 on, each version was run on these 30 cases and the
  next version reacted to what failed there (for example v4 refused only 3 of the 6 refusal
  cases, which led to v4.1 to v4.4). So **scores on this set are optimistic** for v4.x.
- **10 fresh cases** (`eval/heldout/`, 8 to draft, 2 to refuse), written after tuning ended and
  run once per version. This is the honest check, but it is small.

One case is worth 4.2 points on the 30-case set and 12.5 points on the fresh set. Run-to-run
variation of the local model was not measured, so treat gaps of a few cases as noise.

**30 test cases**, all on the same rules (SOP-002 version 3.2):

| What is measured | v3 | v4.4 | v4.5 (current) |
|---|---|---|---|
| Severity right | 14/24 (58 %) | 19/24 (79 %) | 16/24 (67 %) |
| Root cause (6M) right | 20/24 (83 %) | 19/24 (79 %) | 18/24 (75 %) |
| Refused when it should (missing facts, out of scope…) | 6/6 | 5/6 | 5/6 |
| Refused a good case | 1/24 | 1/24 | 1/24 |
| Runs with no valid draft | 0/30 | 0/30 | 1/30 |
| Required documents cited (recall) | 0.55 | 0.77 | 0.77 |
| Similar past deviations found (recall) | 0.10 | 0.57 | 0.45 |
| Citations that really support their claim (judge model) | 18 % (17/96) | not judged | not judged |
| Quotes found in the cited passage (code check) | – | – | 86 % (103/120) |
| Median time per case | 72 s | 107 s | 89 s |

**10 fresh cases:**

| What is measured | v4.4 | v4.5 (current) |
|---|---|---|
| Severity right | 6/8 | 7/8 |
| Root cause (6M) right | 7/8 | 7/8 |
| Refused when it should | 2/2 | 2/2 |
| Refused a good case | 1/8 | 1/8 |
| Required documents cited (recall) | 0.79 | 0.75 |
| Citations that really support their claim (judge model) | 36 % (14/39) | 12 % (4/33) |
| Quotes found in the cited passage (code check) | – | 79 % (26/33) |
| Median time per case | 57 s | 85 s |

**What changed and what it did.** v4.x reads the matching process-SOP sections and the 3
closest past deviations before drafting, asks a short "may I draft this?" question first, and
code checks that a repeat (rule E1) really is a repeat. Against v3, the clear gains are in
citing the right documents (0.55 → 0.77) and finding similar past deviations (0.10 → 0.45-0.57).
Severity went from 14/24 with v3 to between 16 and 20/24 with the v4 versions, and root cause
stayed between 18 and 21/24; differences of a few cases between v4 versions are within noise. The first version (v1, older rules) was at 29 % severity and 42 %
root cause. Every run, including v4 and v4.3, is in [Evaluation](#evaluation).

**Why v4.5 is the current version.** It is not more accurate than v4.4. It adds a short
quote under each citation, checked by code: ✓ when the quote is found in the cited passage,
⚠ when it is not (the app then shows the closest real sentence). That helps the reviewer
triage: in the judge results, only 1 of 16 ⚠ citations supported its claim, against about 1 in
5 ✓ citations. A ✓ proves the quote exists, not that it proves the claim.

**Citation support is the weakest point.** Only 12 % to 36 % of citations fully support their
claim, depending on the version and the set (the judge is another model, `gpt-oss-20b`).
Most citations point to a real, relevant passage that only partly backs the sentence.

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
    E["30 test cases + 10 fresh cases<br/>never indexed"] -. "evaluation only" .-> A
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
All milestones are done: M0 (data), M1 (retrieval), M2 (agent), M3 (evaluation), M4 (review
UI and audit trail), M5 (validation notes, Docker start) and M6 (read-only MCP server). Prompt
v4.5 is the current version.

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
- **Evaluation**: the results tables above, read from `eval/results/`.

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
Runs the agent on the 30 test cases (it sees only the intake fields, never the labels)
and writes `eval/results/<provider>-<prompt version>/`: one raw file per case, then
`results.json` and `results.md`. A case that already has a raw file is skipped, so a run cut
short (for example by Groq's free daily quota) carries on where it stopped. `--cases EVAL-001
EVAL-004` runs a subset; the 10 fresh cases run with
`--cases` and the 10 `HELD-...` IDs, plus `--out eval/results/heldout/<run name>`. Scoring rules are in
`eval/README.md`.

Citation support is checked by a second model, the judge (`JUDGE_MODEL` in `.env`):
```powershell
.\.venv\Scripts\python -m eval.judge eval\results\ollama-investigation_v3
.\.venv\Scripts\python -m eval.judge eval\results\ollama-investigation_v3 --sample 20
.\.venv\Scripts\python -m eval.judge eval\results\ollama-investigation_v3 --agreement
```
The second command writes a blind spot-check sheet (`spot_check.csv`) to fill in by hand;
the third compares it with the judge. `python -m eval.score <run folder>` rebuilds the tables.

### All prompt versions (local model)
Ollama `qwen3:8b` (thinking on, 12k context) on a laptop RTX 4060. Citation support judged by
`openai/gpt-oss-20b`. Every run on the 30 test cases is listed; the raw answers are in
`eval/results/`.

**v4 to v4.5, rules SOP-002 version 3.2** (30 test cases; optimistic, see [Results](#results)):

| Metric | v3 | v4 | v4.3 | v4.4 | v4.5 |
|---|---|---|---|---|---|
| Severity right (24) | 14/24 | 20/24 | 18/24 | 19/24 | 16/24 |
| Root cause (6M) right (24) | 20/24 | 21/24 | 20/24 | 19/24 | 18/24 |
| Refused when it should (6) | 6/6 | 3/6 | 5/6 | 5/6 | 5/6 |
| Refused a good case (24) | 1/24 | 0/24 | 1/24 | 1/24 | 1/24 |
| Runs with no valid draft | 0/30 | 0/30 | 0/30 | 0/30 | 1/30 |
| Required-document recall | 0.55 | 0.84 | 0.79 | 0.77 | 0.77 |
| Similar past deviations found (recall) | 0.10 | 0.57 | 0.57 | 0.57 | 0.45 |
| Citation support rate | 17/96 (18 %) | 38/178 (21 %) | not judged | not judged | not judged |
| Median time per case | 72 s | 116 s | 128 s | 107 s | 89 s |

v4 had the best severity and root-cause scores but drafted 3 of the 6 cases it should have
refused (one of them asked it to release a batch). Drafting when it should refuse is the riskier
error, so v4.1 and v4.2 (tried on practice cases only) and v4.3 added a short "may I draft
this?" triage call, and v4.4 added code checks for repeats (rule E1) and product scope. These
changes were made after seeing the v4 and v4.3 results on these cases, which is why this set
is no longer a clean held-out test for v4.x.

**v1 to v3, rules SOP-002 version 3.1** (version 3.2 later added "Reading the table" notes, so
these are not directly comparable with the table above):

| Metric | v1 | v2 | v3 |
|---|---|---|---|
| Severity right (24) | 7/24 | 8/24 | 15/24 |
| Root cause (6M) right (24) | 10/24 | 13/24 | 19/24 |
| Refused when it should (6) | 6/6 | 6/6 | 5/6 |
| Refused a good case (24) | 1/24 | 2/24 | 1/24 |
| Runs with no valid draft | 8/30 | 4/30 | 0/30 |
| Required-document recall | 0.32 | 0.39 | 0.56 |
| Similar past deviations found (recall) | 0.26 | 0.31 | 0.00 |
| Citation support rate | 9/87 (10 %) | 17/83 (20 %) | 24/107 (22 %) |
| Judge vs spot-check sheet, 20 pairs (second-model check) | – | – | 15/20 agree |
| Median time per case | 94 s | 94 s | 67 s |

v2 tells the model its step budget and to read a section before citing an ID it only saw
inside another passage. v3 gives the core severity and 6M rules up front, sends a draft back
if its severity has no rule ID, and adds two worked examples. v1 to v3 were chosen on the 3
demo deviations and 8 practice cases (`examples/practice/`, now 19), and each was run once on
the 30 cases. With v3 the agent almost stopped searching past deviations (2 of 30 cases), which
is why its similar-deviation recall is 0.0; the v4 case file fixed that. Most of v3's severity
errors rated the deviation one level too low (7 of 9: major as minor, or critical as major).

The spot-check sheet for v3 was labelled by a second model (Claude), not by a person, so it is
a second-model check of the judge, not a human review. It agreed with the judge on 15 of 20
pairs; the judge was more lenient in all 5 disagreements.

## Limitations
- Not validated; no login or electronic signatures (the reviewer types a name).
- Small, home-made test sets (30 + 10 cases, drafted with an LLM and reviewed by the author):
  results are indicative, not proof. v4.x was adjusted after seeing results on the 30 test
  cases, so only the 10 fresh cases are a clean check, and they are very few.
- One small local model; citation support is measured by another model, not yet by a person.
- Many citations still point to a real passage that does not fully support the claim.
- Full list and what a real validation would add: [VALIDATION.md](VALIDATION.md#5-known-gaps-what-a-real-validation-would-still-need).

## Repository layout
| Path | Content |
|---|---|
| `data/` | Fictional SOPs, regulation summaries, past deviations (indexed for search) |
| `eval/cases/` | 30 test cases, **never indexed** (v4.x was adjusted after seeing results on them) |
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

## MCP server
`backend/mcp_server.py` lets any [MCP](https://modelcontextprotocol.io) client (for example
Claude Desktop) query the knowledge base and the review records. It uses the official MCP
Python SDK over stdio, runs locally and needs no API key. It is **read-only**: it has four
tools and none of them writes, and it opens the database in SQLite's read-only mode.

| Tool | Returns |
|---|---|
| `search_sops(query, k)` | Hybrid search over the SOPs and regulation summaries |
| `search_past_deviations(query, k)` | Hybrid search over closed past deviations |
| `get_deviation(id)` | One deviation (`DEV-2026-001`), all its AI drafts and reviewer decisions, every cited passage |
| `get_audit_trail(id)` | Its audit entries and whether the hash chain of the whole trail is intact |

Every passage comes with its source (`passage_id` such as `SOP-007 §5.3`, `doc_id`,
`section`, version) and its exact full text. Inputs are checked: `k` from 1 to 10, a query
of 1 to 500 characters, IDs of the form `DEV-YYYY-NNN`. Every call, rejected calls included,
adds one JSON line to `logs/mcp_calls.jsonl` (`MCP_LOG` changes the path): tool, arguments,
time, number of results, error. That log is kept apart from the audit trail, which records
who created, drafted and approved what and which the server cannot write to.

Claude Desktop config (`%APPDATA%\Claude\claude_desktop_config.json`), with your own path:
```json
{
  "mcpServers": {
    "gmp-deviation-assistant": {
      "command": "C:\\path\\to\\gmp-deviation-assistant\\.venv\\Scripts\\python.exe",
      "args": ["-m", "backend.mcp_server"],
      "env": {"APP_DB": "C:\\path\\to\\gmp-deviation-assistant\\app.db"}
    }
  }
}
```
Restart Claude Desktop after saving. The first search loads the embedding model (a few
seconds).

## License
MIT, see [LICENSE](LICENSE). This covers the code and the fictional data.
The regulation summaries in `data/regulations/` are paraphrases written for this project. Each one
links to its official source; the official texts belong to their publishers.
