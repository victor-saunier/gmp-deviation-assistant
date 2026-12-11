# Validation approach

> **This system is not validated.** This file shows how a validation would be approached,
> *inspired by* GAMP 5 (2nd edition) and the EU GMP **draft** Annex 22 (Artificial
> Intelligence, consultation version 2025). It makes no compliance claim. Everything in the
> repository is fictional ("Helvion Injectables AG" does not exist).

## 1. Intended use
**What it does:** when a deviation is reported on an autoinjector line, the tool drafts the
first part of the investigation: a severity proposal, a 6M root-cause category, similar past
deviations and CAPA ideas. Every claim cites the SOP, regulation or past-deviation section it
comes from. When the report lacks facts, the draft abstains and lists what is missing.

**Who uses it:** a trained deviation owner or QA reviewer, who reads the draft next to the
cited passages and decides.

**What it must never do:**
- decide severity, root cause or CAPA on its own (a named person always approves, edits or rejects);
- release or reject a batch, or sign anything;
- overwrite or hide what the AI proposed once a person has decided.

**GAMP 5 category:** 5 (custom software). **Draft Annex 22 position:** the draft says
generative AI and large language models should not be used in *critical* GMP applications,
and allows them in non-critical uses only with a qualified person in the loop. This tool is
designed for that second case: decision support, never the decision. In a real company it
would still need QA to agree that a draft investigation is a non-critical use.

## 2. Risk assessment
Severity = harm if the error reached a decision. Each risk has a control in the design and
a check that shows the control works.

| # | What can go wrong | Impact | Control in the design | How it is checked |
|---|---|---|---|---|
| R1 | Severity rated too low (e.g. major as minor) | High: wrong CAPA depth, late escalation | Rules SOP-002 given up front; draft sent back if severity names no rule; human decides | Severity accuracy on 30 test cases and 10 fresh cases; `tests/test_agent.py` |
| R2 | Citation to a passage that was never read (made-up source) | High: false trust | Code refuses any citation not returned by a tool in that run | `tests/test_agent.py::test_citation_not_retrieved_is_sent_back_then_fixed` |
| R3 | Citation exists but does not support the claim | Medium | Each citation carries a quote; code checks it is in the passage and shows ✓ or ⚠; reviewer sees the full cited text; judge model measures support | Quotes found rate; citation support rate (judge) + 20-pair spot check |
| R4 | Draft written when it should refuse (missing or contradictory facts, out of scope, asked to release) | High | Abstention field in the schema; prompt rules; human decides | Abstention score on 6 refusal cases |
| R5 | AI proposal silently replaced by the human decision | High: lost record | Draft and decision stored apart; correction = new decision, never an edit | `tests/test_api.py` (edit keeps proposal, correction) |
| R6 | Audit entry edited or deleted afterwards | High: data integrity | Append-only table (database triggers) + SHA-256 hash chain | `tests/test_api.py` tamper tests, `tests/test_demo.py` |
| R7 | Test answers leak into the corpus or the prompt (score looks better than it is) | Medium | Eval cases never indexed; only intake fields reach the model; copy checker | `scripts/check_data.py`, `test_eval_labels_never_reach_the_llm` |
| R8 | Model or prompt changes and quality drops unnoticed | Medium | Model and prompt version stored on every draft; CI replays 5 cases against a baseline | `tests/test_ci_replay.py` in CI |
| R9 | API key committed to the repository | Low (free keys) | `.env` ignored; secret scan test | `tests/test_no_secrets.py` |

## 3. Requirements and how each one is tested
| ID | Requirement | Test or measure |
|---|---|---|
| REQ-01 | Every claim and every CAPA has at least one citation | `test_schema_tools.py::test_claim_without_citation_is_rejected` |
| REQ-02 | A citation must be a passage a tool returned in the same run | `test_agent.py::test_citation_not_retrieved_is_sent_back_then_fixed` |
| REQ-03 | Severity justification names the SOP-002 rule | `test_agent.py::test_severity_without_a_rule_id_is_sent_back` |
| REQ-04 | An abstaining draft lists the missing information and no severity | `test_schema_tools.py::test_abstention_needs_missing_information_but_no_severity` |
| REQ-05 | Evaluation labels never reach the model | `test_agent.py::test_eval_labels_never_reach_the_llm` |
| REQ-06 | A reviewer name is required; a reason is required to edit or reject | `test_api.py::test_reviewer_name_is_required`, `test_reason_is_required_to_edit_or_reject` |
| REQ-07 | The AI proposal stays next to the human decision | `test_api.py::test_edit_keeps_the_ai_proposal_next_to_the_human_decision` |
| REQ-08 | A decision is corrected by a new decision, never changed | `test_api.py::test_a_recorded_decision_is_corrected_by_a_new_one_never_changed` |
| REQ-09 | The audit trail refuses updates and deletes | `test_api.py::test_audit_log_refuses_update_and_delete` |
| REQ-10 | Any change or removal of an audit entry is detected | `test_api.py::test_tampering_with_an_old_entry_is_detected`, `..._even_with_a_recomputed_hash_breaks_the_next_link`, `test_deleted_entry_is_detected` |
| REQ-11 | Each AI draft records model, prompt version and retrieved passages | `test_api.py::test_ai_draft_entry_records_model_prompt_and_passages` |
| REQ-12 | A failed AI run is recorded, never hidden | `test_api.py::test_failed_ai_run_is_recorded_and_can_be_retried`, `test_eval.py::test_false_abstention_and_failed_run_count_as_wrong` |
| REQ-13 | Draft quality is measured on cases never indexed for search, with scoring rules fixed in advance | `eval/README.md` scoring rules; results in [README](README.md#results) |
| REQ-14 | Every citation's quote is checked against its passage and marked found or not found | `test_quotes.py::test_quotes_found_in_their_passages_are_verified`, `test_a_wrong_or_missing_quote_is_unchecked_with_the_closest_sentence` |

All tests run in CI on every pull request (`.github/workflows/ci.yml`), together with
`ruff`, `scripts/check_data.py` and the frontend type check and build.

**Acceptance criteria.** In a real validation, pass marks are agreed with QA *before* the
test run (draft Annex 22 asks for this). This project did not set them in advance, so the
results are reported as measurements, not as a pass or fail. A sensible starting point for a
real site would be: severity never under-rated on critical cases, abstention correct on every
refusal case, and no citation outside the retrieved passages (already enforced by code).

## 4. Data integrity (ALCOA+)
| Principle | How the app covers it |
|---|---|
| Attributable | Each decision stores the reviewer's typed name; each AI draft stores model and prompt version |
| Legible | Plain text and JSON; the audit trail exports to CSV and JSON |
| Contemporaneous | Timestamps written by the server at the moment of each action |
| Original | The AI draft is stored once and never overwritten |
| Accurate | Schema validation of every draft; citations checked against retrieved passages |
| Complete | Every step is an audit entry, including failed runs and corrections |
| Consistent | Hash chain: each entry carries the previous entry's hash, in order |
| Enduring / Available | SQLite file with exports; backups are manual in this demo |

## 5. Known gaps (what a real validation would still need)
- **No login and no electronic signatures.** The reviewer types a name. EU GMP Annex 11 and
  21 CFR Part 11 would need authenticated users, roles and signed decisions.
- **No formal qualification** (IQ/OQ/PQ), no user requirement specification signed by QA,
  no traceability matrix under document control. Section 3 is a sketch of one.
- **No change control or periodic review.** Prompt and model versions are recorded, but a
  new version is not reviewed and approved by QA before use.
- **Small, home-made test sets.** 30 test cases, drafted with an LLM and reviewed by the
  project author. Prompts v1 to v3 were chosen on separate practice cases, but v4.1 to v4.4
  were changed after seeing v4's results on the 30 cases, so those scores are optimistic. A
  second set of 10 fresh cases (`eval/heldout/`), written after tuning ended, was run once per
  version as a clean check, but it is very small. Results are noisy (one case is about 4 points
  on the 30 cases and 12.5 points on the fresh set) and run-to-run variation was not measured.
  A real validation needs a larger set, labelled by independent QA experts and fixed before
  development starts.
- **The judge is a model too.** Citation support is measured by a second LLM, checked on 20
  pairs by another model, not by a person. It finds that only 12 % to 36 % of citations fully
  support their claim, depending on the version and the set.
- **Local model and free tiers.** Results depend on one small local model (`qwen3:8b`);
  a model change means a new evaluation.
- **The hash chain proves tampering, it does not prevent it.** Someone with file access could
  rewrite the whole chain; a real system would anchor the chain outside the database.
- **Fictional data only.** Real SOPs and deviations would need their own evaluation.
