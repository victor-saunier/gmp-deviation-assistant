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
Work in progress. M0 (fictional data set) is done; M1 (retrieval with citations) is in review.

## Repository layout
| Path | Content | Milestone |
|---|---|---|
| `data/` | Fictional SOPs, regulation summaries, past deviations (indexed for retrieval) | M0 |
| `eval/cases/` | 30 held-out evaluation cases — **never indexed** | M0 |
| `scripts/check_data.py` | Data validation + review summary tables | M0 |
| `backend/` | Corpus loader, section chunks, hybrid search (BM25 + embeddings, RRF); later agent, API | M1–M2 |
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

## License
MIT, see [LICENSE](LICENSE). This covers the code and the fictional data.
The regulation summaries in `data/regulations/` are paraphrases written for this project. Each one
links to its official source; the official texts belong to their publishers.
