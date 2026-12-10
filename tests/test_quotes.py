"""v4.5 quoted citations: each citation carries a quote; code marks it verified when the quote
is in the passage (or in the report for REPORT), and never sends the draft back for it."""
import json

import pytest

from backend import case_file
from backend.agent import check_draft, investigate, quote_checks
from backend.schema import SUBMIT_DRAFT, SUBMIT_DRAFT_QUOTES, InvestigationDraft
from tests.test_agent import ScriptedLLM, call

V45 = "investigation_v4_5"
SEEN = {"SOP-002 §5.1", "SOP-007 §5.6"}
REPORT_TEXT = "The feeder jammed for 25 minutes.\nLine stopped, units on hold."
RULE = {"citation": "SOP-002 §5.1",  # bold in the SOP: Markdown marks must not count
        "quote": "The highest severity whose rule applies is the classification."}
LOGBOOK = {"citation": "SOP-007 §5.6",
           "quote": "Every stoppage longer than 10 minutes is recorded in the line logbook"}
FACT = {"citation": "REPORT", "quote": "The feeder jammed for 25 minutes."}
WRONG = {"citation": "SOP-007 §5.6", "quote": "Stoppages are recorded only when QA asks."}


def draft(hypothesis=None, capa_evidence=(LOGBOOK,)):
    hypothesis = hypothesis or {"text": "The feeder jam was not logged",
                                "citations": ["REPORT", "SOP-007 §5.6"],
                                "evidence": [FACT, LOGBOOK]}
    return {"insufficient_evidence": False, "severity": "minor",
            "severity_justification": {"text": "Procedural error, rule m1",
                                       "citations": ["SOP-002 §5.1"], "evidence": [RULE]},
            "root_cause_category": "Man", "root_cause_hypothesis": hypothesis,
            "proposed_capa": [{"type": "corrective", "action": "Log every stoppage",
                               "citations": ["SOP-007 §5.6"], "evidence": list(capa_evidence)}],
            "confidence": "medium"}


def checks(d):
    return {(c["field"], c["citation"]): c
            for c in quote_checks(InvestigationDraft.model_validate(d), REPORT_TEXT)}


def test_quotes_found_in_their_passages_are_verified():
    assert all(c["verified"] and not c["hint"] for c in checks(draft()).values())


def test_a_wrong_or_missing_quote_is_unchecked_with_the_closest_sentence():
    wrong = checks(draft(capa_evidence=(WRONG,)))[("proposed_capa[0]", "SOP-007 §5.6")]
    assert not wrong["verified"]
    assert "Every stoppage longer than 10 minutes is recorded in the line logbook" in wrong["hint"]
    missing = checks(draft(capa_evidence=()))[("proposed_capa[0]", "SOP-007 §5.6")]
    assert not missing["verified"] and missing["quote"] == ""


def test_report_quotes_are_checked_against_the_report():
    invented = {"citation": "REPORT", "quote": "The feeder jammed for two hours."}
    c = checks(draft({"text": "Jam", "citations": ["REPORT"], "evidence": [invented]}))
    assert not c[("root_cause_hypothesis", "REPORT")]["verified"]


def test_bad_quotes_and_rule_table_only_citations_never_send_the_draft_back():
    d = draft({"text": "Jam", "citations": ["SOP-002 §5.1"], "evidence": []},
              capa_evidence=(WRONG,))
    ok, error = check_draft(json.dumps(d), SEEN, V45, "2027-01-10")
    assert error is None and ok.proposed_capa[0].evidence[0].quote == WRONG["quote"]


def test_report_is_a_valid_citation_from_v4_5_only():
    d = draft()
    assert check_draft(json.dumps(d), SEEN, V45, "2027-01-10")[1] is None
    for claim in (d["severity_justification"], d["root_cause_hypothesis"], *d["proposed_capa"]):
        claim.pop("evidence")
    _, error = check_draft(json.dumps(d), SEEN, "investigation_v4_4", "2027-01-10")
    assert "were not returned by any tool" in error and "REPORT" in error


@pytest.mark.parametrize("version, spec", [(V45, SUBMIT_DRAFT_QUOTES),
                                           ("investigation_v4_4", SUBMIT_DRAFT)])
def test_only_v4_5_asks_for_evidence(monkeypatch, version, spec):
    monkeypatch.setenv("PROMPT_VERSION", version)
    monkeypatch.setattr(case_file, "build", lambda intake: ({}, []))  # no embedding model
    llm = ScriptedLLM(call("start_investigation", {}), call("submit_draft", {
        "insufficient_evidence": True, "missing_information": ["x"], "confidence": "low"}))
    case = {"id": "T", "date": "2027-01-10", "area": "assembly", "product": "HX-Pen 1.0 mL",
            "description": "The feeder jammed.", "immediate_actions": "Line stopped."}
    investigate(case, llm)
    assert spec in llm.sent[-1][1]
    assert ('"evidence"' in json.dumps(llm.sent[-1][1])) == (version == V45)


def test_score_counts_verified_quotes_only_for_quoted_drafts():
    from eval.score import _quote_counts
    case = {"description": "The feeder jammed for 25 minutes.", "immediate_actions": ""}
    assert _quote_counts(case, draft(capa_evidence=(WRONG,))) == {"quotes": 4, "quotes_verified": 3}
    old = draft()
    for claim in (old["severity_justification"], old["root_cause_hypothesis"], *old["proposed_capa"]):
        claim.pop("evidence")
    assert _quote_counts(case, old) == {}


def test_support_rate_is_also_given_without_report_citations():
    from eval.judge import support_summary
    pairs = [{"citation": "REPORT", "verdict": "supported"},
             {"citation": "SOP-007 §5.6", "verdict": "supported"},
             {"citation": "SOP-002 §5.1", "verdict": "unsupported"}]
    s = support_summary(pairs)
    assert (s["rate"], s["documents_only"]["rate"]) == (0.667, 0.5)
    assert "documents_only" not in support_summary(pairs[1:])


def test_bold_words_inside_a_sentence_still_match():
    # SOP-003 §5.3 writes "→ **Environment**, even when": PRACTICE-012 failed on this in v5
    quote = {"citation": "SOP-003 §5.3", "quote": "facility and utility systems (HVAC, lighting, "
             "building) → Environment, even when the cause is a breakdown"}
    d = draft()
    d["severity_justification"] = {"text": "Rule m1", "citations": ["SOP-003 §5.3"],
                                   "evidence": [quote]}
    assert checks(d)[("severity_justification", "SOP-003 §5.3")]["verified"]


@pytest.mark.parametrize("quote, found", [
    ("m5: A defect or error was caught by an in-process control ... with no product impact", True),
    ("Every stoppage longer than 10 minutes ... is recorded in the line logbook", False),  # order
    ("A repeat shows the earlier CAPA was not effective", False),  # SOP-002 §5.2, not §5.1
])
def test_quotes_match_on_words_and_may_skip_with_dots(quote, found):
    from backend.agent import quote_found
    from backend.chunks import get_section
    assert quote_found(quote, get_section("SOP-002 §5.1")["text"]) is found
