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
Work in progress. Milestone M0 (fictional data set) is nearly complete.

## Repository layout
| Path | Content | Milestone |
|---|---|---|
| `data/` | Fictional SOPs, regulation summaries, past deviations (indexed for retrieval) | M0 |
| `eval/cases/` | 30 held-out evaluation cases — **never indexed** | M0 |
| `scripts/check_data.py` | Data validation + review summary tables | M0 |
| `backend/` | Corpus loader, section chunks with citation IDs; later retrieval, agent, API | M1–M2 |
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

## License
MIT, see [LICENSE](LICENSE). This covers the code and the fictional data.
The regulation summaries in `data/regulations/` are paraphrases written for this project. Each one
links to its official source; the official texts belong to their publishers.
